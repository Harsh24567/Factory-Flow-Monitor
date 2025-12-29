"""
Person Detector using MobileNet-SSD
Detects and counts persons in a frame
"""

import cv2
import numpy as np
from config import (
    PROTOTXT_PATH,
    MODEL_PATH,
    CONFIDENCE_THRESHOLD,
    PERSON_CLASS_ID
)

class PersonDetector:
    def __init__(self):
        self.net = cv2.dnn.readNetFromCaffe(
            str(PROTOTXT_PATH),
            str(MODEL_PATH)
        )

        self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
        self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

    def detect(self, frame):
        (h, w) = frame.shape[:2]

        blob = cv2.dnn.blobFromImage(
            cv2.resize(frame, (300, 300)),
            0.007843,
            (300, 300),
            127.5
        )

        self.net.setInput(blob)
        detections = self.net.forward()

        count = 0
        boxes = []

        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]

            if confidence > CONFIDENCE_THRESHOLD:
                class_id = int(detections[0, 0, i, 1])

                if class_id == PERSON_CLASS_ID:
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    boxes.append(box.astype("int"))
                    count += 1

        return count, boxes
