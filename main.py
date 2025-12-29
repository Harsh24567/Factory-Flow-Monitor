#!/usr/bin/env python3
"""
Main Factory Attendance System Application
Runs on Raspberry Pi
"""
import cv2
import numpy as np
import time
import logging
import sqlite3
import yaml
import os
from datetime import datetime
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/attendance_system.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FactoryAttendanceSystem:
    def __init__(self, config_path="config/settings.yaml"):
        """Initialize the system with configuration"""
        self.load_config(config_path)
        self.setup_directories()
        self.setup_database()
        self.setup_camera()
        self.setup_detector()
        
        self.active_operators = {}  # operator_id: entry_time
        self.last_detection_time = {}
        self.running = False
        
        logger.info("Factory Attendance System initialized")
    
    def load_config(self, config_path):
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {config_path}")
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            self.config = {
                'camera': {'source': 0, 'width': 640, 'height': 480},
                'detection': {'detection_interval': 1.0},
                'attendance': {'debounce_time': 3}
            }
    
    def setup_directories(self):
        """Create necessary directories"""
        directories = ['logs', 'badges', 'models', 'snapshots', 'backups']
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
        logger.info("Created required directories")
    
    def setup_database(self):
        """Initialize database connection"""
        db_path = self.config.get('database', {}).get('path', 'attendance.db')
        self.db_conn = sqlite3.connect(db_path, check_same_thread=False)
        self.db_conn.row_factory = sqlite3.Row
        logger.info(f"Connected to database: {db_path}")
    
    def setup_camera(self):
        """Initialize camera"""
        try:
            camera_config = self.config['camera']
            self.camera = cv2.VideoCapture(camera_config['source'])
            
            if camera_config['width']:
                self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, camera_config['width'])
            if camera_config['height']:
                self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, camera_config['height'])
            if camera_config.get('fps'):
                self.camera.set(cv2.CAP_PROP_FPS, camera_config['fps'])
            
            ret, frame = self.camera.read()
            if ret:
                logger.info(f"Camera initialized: {frame.shape[1]}x{frame.shape[0]}")
            else:
                logger.error("Failed to read from camera")
        except Exception as e:
            logger.error(f"Camera setup failed: {e}")
            self.camera = None
    
    def setup_detector(self):
        """Setup ArUco marker detector"""
        try:
            aruco_dict_name = self.config['detection'].get('aruco_dict', 'DICT_6X6_250')
            
            aruco_dicts = {
                'DICT_4X4_50': cv2.aruco.DICT_4X4_50,
                'DICT_4X4_100': cv2.aruco.DICT_4X4_100,
                'DICT_4X4_250': cv2.aruco.DICT_4X4_250,
                'DICT_4X4_1000': cv2.aruco.DICT_4X4_1000,
                'DICT_5X5_50': cv2.aruco.DICT_5X5_50,
                'DICT_5X5_100': cv2.aruco.DICT_5X5_100,
                'DICT_5X5_250': cv2.aruco.DICT_5X5_250,
                'DICT_5X5_1000': cv2.aruco.DICT_5X5_1000,
                'DICT_6X6_50': cv2.aruco.DICT_6X6_50,
                'DICT_6X6_100': cv2.aruco.DICT_6X6_100,
                'DICT_6X6_250': cv2.aruco.DICT_6X6_250,
                'DICT_6X6_1000': cv2.aruco.DICT_6X6_1000,
                'DICT_7X7_50': cv2.aruco.DICT_7X7_50,
                'DICT_7X7_100': cv2.aruco.DICT_7X7_100,
                'DICT_7X7_250': cv2.aruco.DICT_7X7_250,
                'DICT_7X7_1000': cv2.aruco.DICT_7X7_1000,
            }
            
            self.aruco_dict = cv2.aruco.getPredefinedDictionary(aruco_dicts[aruco_dict_name])
            self.aruco_params = cv2.aruco.DetectorParameters()
            
            logger.info(f"ArUco detector initialized with {aruco_dict_name}")
        except Exception as e:
            logger.error(f"Detector setup failed: {e}")
            raise
    
    def setup_detector(self):
        try:
            aruco_dict_name = self.config['detection'].get('aruco_dict', 'DICT_6X6_250')

            aruco_dicts = {
                'DICT_6X6_250': cv2.aruco.DICT_6X6_250,
            }

            self.aruco_dict = cv2.aruco.getPredefinedDictionary(
                aruco_dicts[aruco_dict_name]
            )

            self.aruco_params = cv2.aruco.DetectorParameters()

            self.aruco_detector = cv2.aruco.ArucoDetector(
                self.aruco_dict,
                self.aruco_params
            )

            logger.info(f"ArUco detector initialized with {aruco_dict_name}")

        except Exception as e:
            logger.error(f"Detector setup failed: {e}")
            raise


    
    def process_detection(self, operator_id, position):
        """Process detection and log attendance"""
        current_time = time.time()
        
        debounce_time = self.config['attendance'].get('debounce_time', 3)
        if operator_id in self.last_detection_time:
            time_diff = current_time - self.last_detection_time[operator_id]
            if time_diff < debounce_time:
                return None
        
        self.last_detection_time[operator_id] = current_time
        
        cursor = self.db_conn.cursor()
        cursor.execute(
            "SELECT id, full_name FROM operators WHERE badge_id = ? AND is_active = 1",
            (operator_id,)
        )
        operator = cursor.fetchone()
        
        if not operator:
            logger.warning(f"Unknown badge detected: {operator_id}")
            self.log_system_event('WARNING', 'Detection', f'Unknown badge ID: {operator_id}')
            return None
        
        operator_db_id, operator_name = operator
        
        event_type = 'OUT' if operator_db_id in self.active_operators else 'IN'
        
        if event_type == 'IN':
            self.active_operators[operator_db_id] = current_time
            duration = None
            logger.info(f"Operator IN: {operator_name} (ID: {operator_db_id})")
        else:
            entry_time = self.active_operators.pop(operator_db_id)
            duration = current_time - entry_time
            logger.info(f"Operator OUT: {operator_name} (ID: {operator_db_id}), Duration: {duration:.1f}s")
        
        self.log_attendance(operator_db_id, event_type, position, duration)
        
        return {
            'operator_id': operator_db_id,
            'badge_id': operator_id,
            'name': operator_name,
            'event': event_type,
            'timestamp': datetime.now().isoformat(),
            'duration': duration
        }
    
    def log_attendance(self, operator_id, event_type, position, duration=None):
        """Log attendance event to database"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute(
                """
                INSERT INTO attendance_logs 
                (operator_id, event_type, detection_confidence, badge_position_x, badge_position_y)
                VALUES (?, ?, ?, ?, ?)
                """,
                (operator_id, event_type, 1.0, int(position[0]), int(position[1]))
            )
            self.db_conn.commit()
            
            self.log_system_event(
                'INFO', 
                'Attendance', 
                f"Operator {operator_id}: {event_type} logged"
            )
            
        except Exception as e:
            logger.error(f"Failed to log attendance: {e}")
    
    def log_system_event(self, level, component, message, details=None):
        """Log system event to database"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute(
                "INSERT INTO system_logs (log_level, component, message, details) VALUES (?, ?, ?, ?)",
                (level, component, message, details)
            )
            self.db_conn.commit()
        except Exception as e:
            logger.error(f"Failed to log system event: {e}")
    
    def run(self):
        """Main loop"""
        if not self.camera:
            logger.error("Camera not available. Exiting.")
            return
        
        self.running = True
        logger.info("Starting attendance system...")
        
        detection_interval = self.config['detection'].get('detection_interval', 1.0)
        last_detection_time = 0
        
        try:
            while self.running:
                ret, frame = self.camera.read()
                if not ret:
                    logger.warning("Failed to read frame from camera")
                    time.sleep(1)
                    continue
                
                current_time = time.time()
                
                if current_time - last_detection_time >= detection_interval:
                    detected = self.detect_markers(frame)
                    
                    for marker in detected:
                        event = self.process_detection(marker['id'], marker['center'])
                        if event:
                            logger.info(f"Event: {event}")
                    
                    last_detection_time = current_time
                
                if self.config.get('system', {}).get('debug', False):
                    self.display_frame(frame, detected)
                
                time.sleep(0.01)
                
        except KeyboardInterrupt:
            logger.info("Shutdown requested by user")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
        finally:
            self.cleanup()
    
    def display_frame(self, frame, detected_markers=None):
        """Display frame with detections (for debugging)"""
        if detected_markers:
            cv2.aruco.drawDetectedMarkers(frame, 
                                        [m['corners'] for m in detected_markers],
                                        [m['id'] for m in detected_markers])
            
            for marker in detected_markers:
                x, y = map(int, marker['center'])
                cv2.putText(frame, f"ID: {marker['id']}", (x, y-10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        active_count = len(self.active_operators)
        cv2.putText(frame, f"Active: {active_count}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, timestamp, (10, frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow("Factory Attendance System", frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            self.running = False
    
    def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up resources...")
        
        if hasattr(self, 'camera') and self.camera:
            self.camera.release()
        
        if hasattr(self, 'db_conn'):
            self.db_conn.close()
        
        cv2.destroyAllWindows()
        logger.info("Cleanup complete")

def main():
    """Main entry point"""
    print("=" * 60)
    print("Factory Attendance System - Raspberry Pi")
    print("=" * 60)
    
    system = FactoryAttendanceSystem()
    
    system.run()

if __name__ == "__main__":
    main()