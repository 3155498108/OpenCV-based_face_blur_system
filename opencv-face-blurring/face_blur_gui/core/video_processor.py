"""Video processing module for face blurring."""

import os
import cv2
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal
from .face_detector import FaceDetector
from .image_processor import anonymize_face_simple, anonymize_face_pixelate


class VideoProcessor(QObject):
    """Processor for blurring faces in videos."""
    
    # Signals for progress updates
    progress_updated = pyqtSignal(int)       # Progress percentage (0-100)
    frame_processed = pyqtSignal(np.ndarray) # Current processed frame
    finished = pyqtSignal(bool, str)         # Success status, message
    
    def __init__(self, detector: FaceDetector):
        """
        Initialize the video processor.
        
        Args:
            detector: FaceDetector instance
        """
        super().__init__()
        self.detector = detector
        self._is_running = False
    
    def process_video(self, input_path: str, output_path: str, 
                     method: str = "simple", factor: float = 3.0, 
                     blocks: int = 20):
        """
        Process a video file and blur faces.
        
        Args:
            input_path: Path to input video
            output_path: Path to save output video
            method: Blurring method ('simple' or 'pixelated')
            factor: Blur factor for simple method
            blocks: Number of blocks for pixelated method
        """
        self._is_running = True
        
        try:
            # Open input video
            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                self.finished.emit(False, f"Cannot open video: {input_path}")
                return
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Determine codec based on output extension
            ext = os.path.splitext(output_path)[1].lower()
            if ext == '.mp4':
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            elif ext == '.avi':
                fourcc = cv2.VideoWriter_fourcc(*'XVID')
            else:
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            
            # Create video writer
            out = cv2.VideoWriter(output_path, fourcc, fps, 
                                 (frame_width, frame_height))
            
            if not out.isOpened():
                cap.release()
                self.finished.emit(False, f"Cannot create output video: {output_path}")
                return
            
            # Process frames
            frame_count = 0
            while self._is_running:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Detect faces
                faces = self.detector.detect(frame)
                
                # Blur each face
                for (startX, startY, endX, endY) in faces:
                    face = frame[startY:endY, startX:endX]
                    
                    if method == "simple":
                        face = anonymize_face_simple(face, factor)
                    else:
                        face = anonymize_face_pixelate(face, blocks)
                    
                    frame[startY:endY, startX:endX] = face
                
                # Write frame
                out.write(frame)
                
                # Update progress
                frame_count += 1
                progress = int((frame_count / total_frames) * 100)
                self.progress_updated.emit(progress)
                
                # Emit every 5th frame for preview (to reduce overhead)
                if frame_count % 5 == 0:
                    self.frame_processed.emit(frame.copy())
            
            # Cleanup
            cap.release()
            out.release()
            
            if self._is_running:
                self.finished.emit(True, f"Video saved to: {output_path}")
            else:
                self.finished.emit(False, "Processing cancelled by user")
                
        except Exception as e:
            self.finished.emit(False, f"Error processing video: {str(e)}")
    
    def stop(self):
        """Stop the video processing."""
        self._is_running = False
