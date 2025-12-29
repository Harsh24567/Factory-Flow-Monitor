import cv2
import numpy as np
import time
import logging
import sqlite3
import yaml
from datetime import datetime
from pathlib import Path
from person_detector import PersonDetector


Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/attendance_system.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class FactoryAttendanceSystem:

    def __init__(self, config_path="config/settings.yaml"):
        self.load_config(config_path)
        self.setup_directories()
        self.setup_database()
        self.setup_camera()
        self.setup_detector()
        self.person_detector = PersonDetector()

        self.active_operators = {}
        self.last_detection_time = {}

        self.running = True
        logger.info("System initialized successfully")


    def load_config(self, path):
        try:
            with open(path, "r") as f:
                self.config = yaml.safe_load(f)
            logger.info("Configuration loaded")
        except Exception:
            logger.warning("Config not found. Using defaults.")
            self.config = {
                "camera": {"source": 0, "width": 640, "height": 480, "fps": 10},
                "detection": {"interval": 1.0},
                "attendance": {"debounce_time": 3},
                "database": {"path": "attendance.db"},
                "system": {"debug": True}
            }

    def setup_directories(self):
        for d in ["logs", "snapshots", "backups"]:
            Path(d).mkdir(exist_ok=True)


    def setup_database(self):
        db_path = self.config["database"]["path"]
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        logger.info(f"Database connected: {db_path}")


    def setup_camera(self):
        cam_cfg = self.config["camera"]
        self.cap = cv2.VideoCapture(cam_cfg["source"])

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_cfg["width"])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_cfg["height"])
        self.cap.set(cv2.CAP_PROP_FPS, cam_cfg["fps"])

        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Camera could not be opened")

        logger.info(f"Camera ready: {frame.shape[1]}x{frame.shape[0]}")


    def setup_detector(self):
        self.aruco_dict = cv2.aruco.getPredefinedDictionary(
            cv2.aruco.DICT_6X6_250
        )
        self.aruco_params = cv2.aruco.DetectorParameters()
        self.aruco_detector = cv2.aruco.ArucoDetector(
            self.aruco_dict, self.aruco_params
        )
        logger.info("ArUco detector initialized")

    def detect_markers(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids, _ = self.aruco_detector.detectMarkers(gray)

        detections = []
        if ids is not None:
            for i, mid in enumerate(ids):
                center = corners[i][0].mean(axis=0)
                detections.append({
                    "id": int(mid[0]),
                    "corners": corners[i],
                    "center": center
                })
        return detections


    def process_detection(self, badge_id, position):
        now = time.time()
        debounce = self.config["attendance"]["debounce_time"]

        if badge_id in self.last_detection_time:
            if now - self.last_detection_time[badge_id] < debounce:
                return

        self.last_detection_time[badge_id] = now

        cur = self.db.cursor()
        cur.execute(
            "SELECT id, full_name FROM operators WHERE badge_id=? AND is_active=1",
            (badge_id,)
        )
        row = cur.fetchone()

        if not row:
            logger.warning(f"Unknown badge: {badge_id}")
            return

        op_id, name = row["id"], row["full_name"]

        if op_id not in self.active_operators:
            self.active_operators[op_id] = now
            event = "IN"
            logger.info(f"[IN ] {name}")
        else:
            start = self.active_operators.pop(op_id)
            duration = int(now - start)
            event = "OUT"
            logger.info(f"[OUT] {name} ({duration}s)")

        cur.execute(
            """
            INSERT INTO attendance_logs
            (operator_id, event_type, badge_position_x, badge_position_y)
            VALUES (?, ?, ?, ?)
            """,
            (op_id, event, int(position[0]), int(position[1]))
        )
        self.db.commit()


    def draw_ui(self, frame, detections):
        if detections:
            cv2.aruco.drawDetectedMarkers(
                frame,
                [d["corners"] for d in detections],
                np.array([[d["id"]] for d in detections])
            )

        # Badge-based attendance
        cv2.putText(
            frame,
            f"Active (Badges): {len(self.active_operators)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        # Person-based occupancy
        cv2.putText(
            frame,
            f"Count (Persons): {self.current_person_count}",
            (10, 65),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 0, 0),
            2
        )
        cv2.imshow("Factory Attendance System", frame)



    def run(self):
        last_detect = 0
        interval = self.config.get("detection", {}).get("interval", 1.0)

        logger.info("Entering main loop")

        try:
            while self.running:

                # -------------------------------------------------
                # 1. Read camera frame
                # -------------------------------------------------
                ret, frame = self.cap.read()
                if not ret:
                    logger.warning("Camera frame not received")
                    time.sleep(0.1)
                    continue

                # -------------------------------------------------
                # 2. Person detection (continuous, no identity)
                # -------------------------------------------------
                try:
                    count, _ = self.person_detector.detect(frame)
                    self.current_person_count = count
                except Exception as e:
                    logger.error(f"Person detection error (ignored): {e}")

                detections = []

                # -------------------------------------------------
                # 3. Badge detection (event-based)
                # -------------------------------------------------
                now = time.time()
                if now - last_detect >= interval:
                    try:
                        detections = self.detect_markers(frame)
                        for d in detections:
                            self.process_detection(d["id"], d["center"])
                    except Exception as e:
                        logger.error(f"Badge detection error (ignored): {e}")

                    last_detect = now

                # -------------------------------------------------
                # 4. UI
                # -------------------------------------------------
                self.draw_ui(frame, detections)

                # -------------------------------------------------
                # 5. Exit key
                # -------------------------------------------------
                if cv2.waitKey(10) & 0xFF == ord("q"):
                    logger.info("Exit requested by user")
                    break

        except Exception:
            logger.exception("Fatal loop error")

        finally:
            self.cleanup()




    def cleanup(self):
        logger.info("Shutting down system")
        self.cap.release()
        self.db.close()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    print("=" * 60)
    print("Factory Attendance System")
    print("=" * 60)

    app = FactoryAttendanceSystem()
    app.run()
