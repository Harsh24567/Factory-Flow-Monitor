"""
Generate ArUco badges for Factory Attendance System
Run on Development PC
"""
import cv2
import numpy as np
from pathlib import Path

def generate_badges(
    start_id=101,
    count=5,
    badge_size=400,
    border_size=50,
    output_dir="badges"
):
    Path(output_dir).mkdir(exist_ok=True)

    aruco_dict = cv2.aruco.getPredefinedDictionary(
        cv2.aruco.DICT_6X6_250
    )

    print(f"Generating {count} ArUco badges...")

    for i in range(count):
        badge_id = start_id + i

        marker = cv2.aruco.generateImageMarker(
            aruco_dict, badge_id, badge_size
        )

        badge = cv2.copyMakeBorder(
            marker,
            border_size, border_size,
            border_size, border_size,
            cv2.BORDER_CONSTANT,
            value=255
        )

        label = f"OPERATOR {badge_id}"
        cv2.putText(
            badge,
            label,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 0),
            2
        )

        output_path = Path(output_dir) / f"operator_{badge_id}.png"
        cv2.imwrite(str(output_path), badge)

        print(f"✓ Badge generated: {output_path}")

    print("\nBadge generation complete.")
    print("Print these badges (min 8cm x 8cm) and laminate them.")


if __name__ == "__main__":
    generate_badges()
