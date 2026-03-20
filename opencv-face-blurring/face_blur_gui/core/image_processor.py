"""Image processing module for face blurring."""

import cv2
import numpy as np
from typing import Optional
from .face_detector import FaceDetector


def anonymize_face_simple(image: np.ndarray, factor: float = 3.0) -> np.ndarray:
    """
    Apply Gaussian blur to anonymize a face.
    
    Args:
        image: Face ROI image
        factor: Blur intensity factor (higher = more blur)
        
    Returns:
        Blurred face image
    """
    (h, w) = image.shape[:2]
    kW = int(w / factor)
    kH = int(h / factor)
    
    # Ensure kernel dimensions are odd
    if kW % 2 == 0:
        kW -= 1
    if kH % 2 == 0:
        kH -= 1
    
    # Ensure minimum kernel size
    kW = max(kW, 3)
    kH = max(kH, 3)
    
    return cv2.GaussianBlur(image, (kW, kH), 0)


def anonymize_face_pixelate(image: np.ndarray, blocks: int = 20) -> np.ndarray:
    """
    Apply pixelation effect to anonymize a face.
    
    Args:
        image: Face ROI image
        blocks: Number of pixel blocks (higher = more pixelated)
        
    Returns:
        Pixelated face image
    """
    (h, w) = image.shape[:2]
    xSteps = np.linspace(0, w, blocks + 1, dtype="int")
    ySteps = np.linspace(0, h, blocks + 1, dtype="int")
    
    # Create a copy to avoid modifying original
    result = image.copy()
    
    # Loop over blocks
    for i in range(1, len(ySteps)):
        for j in range(1, len(xSteps)):
            startX = xSteps[j - 1]
            startY = ySteps[i - 1]
            endX = xSteps[j]
            endY = ySteps[i]
            
            # Extract ROI and compute mean color
            roi = result[startY:endY, startX:endX]
            (B, G, R) = [int(x) for x in cv2.mean(roi)[:3]]
            
            # Draw rectangle with mean color
            cv2.rectangle(result, (startX, startY), (endX, endY),
                         (B, G, R), -1)
    
    return result


class ImageProcessor:
    """Processor for blurring faces in images."""
    
    def __init__(self, detector: FaceDetector):
        """
        Initialize the image processor.
        
        Args:
            detector: FaceDetector instance
        """
        self.detector = detector
    
    def process(self, image_path: str, method: str = "simple", 
                factor: float = 3.0, blocks: int = 20) -> Optional[np.ndarray]:
        """
        Process an image file and blur faces.
        
        Args:
            image_path: Path to input image
            method: Blurring method ('simple' or 'pixelated')
            factor: Blur factor for simple method
            blocks: Number of blocks for pixelated method
            
        Returns:
            Processed image as numpy array, or None if loading failed
        """
        image = cv2.imread(image_path)
        if image is None:
            return None
        
        return self.process_array(image, method, factor, blocks)
    
    def process_array(self, image: np.ndarray, method: str = "simple",
                     factor: float = 3.0, blocks: int = 20) -> np.ndarray:
        """
        Process a numpy array image and blur faces.
        
        Args:
            image: Input image as numpy array
            method: Blurring method ('simple' or 'pixelated')
            factor: Blur factor for simple method
            blocks: Number of blocks for pixelated method
            
        Returns:
            Processed image with blurred faces
        """
        result = image.copy()
        faces = self.detector.detect(image)
        
        for (startX, startY, endX, endY) in faces:
            face = result[startY:endY, startX:endX]
            
            if method == "simple":
                face = anonymize_face_simple(face, factor)
            else:
                face = anonymize_face_pixelate(face, blocks)
            
            result[startY:endY, startX:endX] = face
        
        return result
    
    def get_face_count(self, image: np.ndarray) -> int:
        """Get the number of faces detected in the image."""
        faces = self.detector.detect(image)
        return len(faces)
