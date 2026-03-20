"""Preview widget for comparing original and processed images."""

import cv2
import numpy as np
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QSplitter, QGraphicsView, QGraphicsScene,
    QGraphicsPixmapItem, QPushButton, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage


class ImageLabel(QLabel):
    """Custom label for displaying images with zoom support."""
    
    def __init__(self, title="Image", parent=None):
        super().__init__(parent)
        self.title = title
        self.setMinimumSize(200, 200)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                background-color: #1e1e1e;
                border: 1px solid #3d3d3d;
                color: #666666;
            }
        """)
        self.setText(f"{title}\n(暂无图片)")
        self._original_pixmap = None
        self._scale = 1.0
    
    def set_image(self, image: np.ndarray):
        """Set image from numpy array (BGR format)."""
        if image is None:
            self.clear_image()
            return
        
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        
        # Convert to QImage and then QPixmap
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        self._original_pixmap = pixmap
        self._update_display()
    
    def set_pixmap(self, pixmap: QPixmap):
        """Set image from QPixmap."""
        self._original_pixmap = pixmap
        self._update_display()
    
    def clear_image(self):
        """Clear the displayed image."""
        self._original_pixmap = None
        self._scale = 1.0
        self.setText(f"{self.title}\n(暂无图片)")
    
    def _update_display(self):
        """Update the displayed image."""
        if self._original_pixmap is None:
            return
        
        # Scale pixmap to fit label while maintaining aspect ratio
        scaled = self._original_pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        super().setPixmap(scaled)
    
    def resizeEvent(self, event):
        """Handle resize to update image display."""
        super().resizeEvent(event)
        if self._original_pixmap is not None:
            self._update_display()


class PreviewWidget(QWidget):
    """Widget for previewing original and processed images side by side."""
    
    save_requested = pyqtSignal()  # Emitted when save button is clicked
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self._original_image = None
        self._processed_image = None
    
    def _init_ui(self):
        """Initialize the UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create splitter for side-by-side view
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Original image
        self.original_label = ImageLabel("原图")
        self.splitter.addWidget(self.original_label)
        
        # Processed image
        self.processed_label = ImageLabel("处理后")
        self.splitter.addWidget(self.processed_label)
        
        # Set equal sizes
        self.splitter.setSizes([500, 500])
        
        layout.addWidget(self.splitter)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        self.info_label = QLabel("未加载图片")
        controls_layout.addWidget(self.info_label)
        
        controls_layout.addStretch()
        
        self.save_btn = QPushButton("保存结果")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.save_requested.emit)
        controls_layout.addWidget(self.save_btn)
        
        layout.addLayout(controls_layout)
    
    def set_original(self, image: np.ndarray):
        """Set the original image."""
        self._original_image = image.copy() if image is not None else None
        self.original_label.set_image(self._original_image)
        self._update_info()
    
    def set_processed(self, image: np.ndarray):
        """Set the processed image."""
        self._processed_image = image.copy() if image is not None else None
        self.processed_label.set_image(self._processed_image)
        self.save_btn.setEnabled(self._processed_image is not None)
        self._update_info()
    
    def set_comparison(self, original: np.ndarray, processed: np.ndarray):
        """Set both images for comparison."""
        self.set_original(original)
        self.set_processed(processed)
    
    def clear(self):
        """Clear both images."""
        self._original_image = None
        self._processed_image = None
        self.original_label.clear_image()
        self.processed_label.clear_image()
        self.save_btn.setEnabled(False)
        self.info_label.setText("未加载图片")
    
    def _update_info(self):
        """Update the info label."""
        if self._original_image is not None:
            h, w = self._original_image.shape[:2]
            info = f"尺寸: {w}x{h}"
            self.info_label.setText(info)
    
    def get_processed_image(self) -> np.ndarray:
        """Get the processed image."""
        return self._processed_image
    
    def has_processed_image(self) -> bool:
        """Check if there's a processed image available."""
        return self._processed_image is not None
