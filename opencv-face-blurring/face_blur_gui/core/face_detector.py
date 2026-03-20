"""Face detection module using OpenCV DNN."""

import os
import cv2
import numpy as np
from typing import List, Tuple


class FaceDetector:
    """Deep learning-based face detector using OpenCV DNN."""
    
    def __init__(self, model_path: str, confidence: float = 0.5):
        """
        Initialize the face detector.
        
        Args:
            model_path: Path to the directory containing deploy.prototxt and 
                       res10_300x300_ssd_iter_140000.caffemodel
            confidence: Minimum confidence threshold for detections (0-1)
        """
        self.confidence = confidence
        self.model_path = model_path
        
        # Load the model
        prototxt_path = os.path.join(model_path, "deploy.prototxt")
        weights_path = os.path.join(model_path, "res10_300x300_ssd_iter_140000.caffemodel")
        
        if not os.path.exists(prototxt_path):
            raise FileNotFoundError(f"Prototxt file not found: {prototxt_path}")
        if not os.path.exists(weights_path):
            raise FileNotFoundError(f"Weights file not found: {weights_path}")
        
        self.net = cv2.dnn.readNet(prototxt_path, weights_path)
    
    def detect(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces in the input image.
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            List of face bounding boxes as (startX, startY, endX, endY) tuples
        """
        (h, w) = image.shape[:2]
        
        # Create blob from image
        blob = cv2.dnn.blobFromImage(image, 1.0, (300, 300),
                                     (104.0, 177.0, 123.0))
        
        # Pass the blob through the network
        self.net.setInput(blob)
        detections = self.net.forward()
        
        # Extract face locations
        faces = []
        for i in range(0, detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            
            # Filter out weak detections
            if confidence > self.confidence:
                # Compute bounding box coordinates
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (startX, startY, endX, endY) = box.astype("int")
                
                # Ensure coordinates are within image bounds
                startX = max(0, startX)
                startY = max(0, startY)
                endX = min(w, endX)
                endY = min(h, endY)
                
                faces.append((startX, startY, endX, endY))
        
        return faces
    
    def set_confidence(self, confidence: float):
        """Update the detection confidence threshold."""
        self.confidence = confidence
