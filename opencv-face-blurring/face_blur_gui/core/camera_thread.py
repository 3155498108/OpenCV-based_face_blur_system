"""Camera thread for real-time face blurring."""

import cv2
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal
from .face_detector import FaceDetector
from .image_processor import anonymize_face_simple, anonymize_face_pixelate


class CameraThread(QThread):
    """Thread for capturing and processing camera feed."""
    
    frame_ready = pyqtSignal(np.ndarray)  # Processed frame
    fps_updated = pyqtSignal(float)        # Current FPS
    error_occurred = pyqtSignal(str)       # Error message
    
    def __init__(self, detector: FaceDetector, device_id: int = 0):
        """
        Initialize the camera thread.
        
        Args:
            detector: FaceDetector instance
            device_id: Camera device ID (default 0 for primary camera)
        """
        super().__init__()
        self.detector = detector
        self.device_id = device_id
        self._is_running = False
        
        # Processing settings
        self.method = "simple"
        self.factor = 3.0
        self.blocks = 20
    
    def run(self):
        """Main thread loop."""
        cap = cv2.VideoCapture(self.device_id)
        
        if not cap.isOpened():
            self.error_occurred.emit(f"Cannot open camera device {self.device_id}")
            return
        
        # Set resolution for better performance
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self._is_running = True
        fps_counter = 0
        fps_time = cv2.getTickCount()
        current_fps = 0.0
        
        while self._is_running:
            ret, frame = cap.read()
            
            if not ret:
                continue
            
            # Detect faces
            faces = self.detector.detect(frame)
            
            # Blur each face
            for (startX, startY, endX, endY) in faces:
                face = frame[startY:endY, startX:endX]
                
                if self.method == "simple":
                    face = anonymize_face_simple(face, self.factor)
                else:
                    face = anonymize_face_pixelate(face, self.blocks)
                
                frame[startY:endY, startX:endX] = face
            
            # Calculate FPS
            fps_counter += 1
            current_time = cv2.getTickCount()
            time_diff = (current_time - fps_time) / cv2.getTickFrequency()
            
            if time_diff >= 1.0:  # Update FPS every second
                current_fps = fps_counter / time_diff
                fps_counter = 0
                fps_time = current_time
                self.fps_updated.emit(current_fps)
            
            # Draw FPS on frame
            cv2.putText(frame, f"FPS: {current_fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Draw face count
            cv2.putText(frame, f"Faces: {len(faces)}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Emit processed frame
            self.frame_ready.emit(frame)
        
        cap.release()
    
    def stop(self):
        """Stop the camera thread."""
        self._is_running = False
        self.wait(1000)  # Wait up to 1 second for thread to finish
    
    def update_settings(self, method: str = None, factor: float = None, 
                       blocks: int = None):
        """
        Update processing settings dynamically.
        
        Args:
            method: Blurring method ('simple' or 'pixelated')
            factor: Blur factor for simple method
            blocks: Number of blocks for pixelated method
        """
        if method is not None:
            self.method = method
        if factor is not None:
            self.factor = factor
        if blocks is not None:
            self.blocks = blocks
