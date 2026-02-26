# camera.py — TRAP System
# Based on EbenKouao/pi-camera-stream-flask
# Uses full device path to bypass OpenCV enumeration issues on Pi

import cv2
from imutils.video import WebcamVideoStream
import time
from datetime import datetime
import numpy as np
import os


class VideoCamera(object):
    def __init__(self, flip=False, file_type=".jpg", photo_string="trap_capture"):
        self.flip         = flip
        self.file_type    = file_type
        self.photo_string = photo_string
        self._last_frame  = None

        # Pass full device path string — bypasses OpenCV's broken enumeration on Pi
        # v4l2-ctl confirmed webcam is at /dev/video0
        print("[CAMERA] Starting stream on /dev/video0 ...")
        self.vs = WebcamVideoStream(src="/dev/video0").start()
        time.sleep(2.0)     # warm-up — same as Eben's repo

        # Verify we're actually getting frames
        ok = False
        for _ in range(20):
            f = self.vs.read()
            if f is not None and f.mean() > 1.0:
                ok = True
                self._last_frame = f.copy()
                break
            time.sleep(0.1)

        if not ok:
            self.vs.stop()
            # Fallback: try /dev/video2 (second USB capture node)
            print("[CAMERA] /dev/video0 gave no frames, trying /dev/video2 ...")
            self.vs = WebcamVideoStream(src="/dev/video2").start()
            time.sleep(2.0)
            for _ in range(20):
                f = self.vs.read()
                if f is not None and f.mean() > 1.0:
                    ok = True
                    self._last_frame = f.copy()
                    break
                time.sleep(0.1)

        if not ok:
            raise RuntimeError("Webcam found but no valid frames received.")

        os.makedirs("captures", exist_ok=True)
        self.capture_dir = "captures"
        print("[CAMERA] Ready ✓")

    def __del__(self):
        if hasattr(self, 'vs'):
            self.vs.stop()

    def flip_if_needed(self, frame):
        if self.flip:
            return np.flip(frame, 0)
        return frame

    def add_timestamp_overlay(self, frame):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (frame.shape[1], 60), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)
        cv2.putText(frame, ts, (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, "TRAP - Apple Snail Detection | JPNHS", (10, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 180), 1)
        return frame

    def get_frame(self):
        frame = self.vs.read()

        if frame is None or not hasattr(frame, 'mean'):
            frame = self._last_frame if self._last_frame is not None \
                    else np.zeros((480, 640, 3), dtype=np.uint8)
        else:
            self._last_frame = frame.copy()

        frame = self.flip_if_needed(frame)
        frame = self.add_timestamp_overlay(frame)
        ret, jpeg = cv2.imencode(self.file_type, frame,
                                 [cv2.IMWRITE_JPEG_QUALITY, 70])
        self.previous_frame = jpeg
        return jpeg.tobytes()

    def take_picture(self):
        frame = self.vs.read() or self._last_frame
        if frame is None:
            raise RuntimeError("No frame available.")
        frame    = self.flip_if_needed(frame)
        frame    = self.add_timestamp_overlay(frame)
        ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(self.capture_dir,
                                f"{self.photo_string}_{ts}{self.file_type}")
        cv2.imwrite(filename, frame)
        return filename
