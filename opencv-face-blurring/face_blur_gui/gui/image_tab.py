"""Image processing tab."""

import os
import cv2
import numpy as np
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QFileDialog, QMessageBox, QLabel
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDragEnterEvent, QDropEvent

from face_blur_gui.core.image_processor import ImageProcessor
from .preview_widget import PreviewWidget


class ImageTab(QWidget):
    """Tab for processing single images."""
    
    def __init__(self, image_processor: ImageProcessor, parent=None):
        super().__init__(parent)
        self.image_processor = image_processor
        self._current_image_path = None
        self._current_original = None
        self._current_processed = None
        self._init_ui()
        
        # Enable drag and drop
        self.setAcceptDrops(True)
    
    def _init_ui(self):
        """Initialize the UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # Top controls
        controls_layout = QHBoxLayout()
        
        self.load_btn = QPushButton("📁 选择图片")
        self.load_btn.setToolTip("支持格式: JPG, PNG, BMP, TIFF")
        self.load_btn.clicked.connect(self._load_image)
        controls_layout.addWidget(self.load_btn)
        
        self.process_btn = QPushButton("▶ 开始处理")
        self.process_btn.setEnabled(False)
        self.process_btn.clicked.connect(self._process_image)
        controls_layout.addWidget(self.process_btn)
        
        controls_layout.addStretch()
        
        # Help label
        help_label = QLabel("💡 提示: 也可以直接拖拽图片到窗口")
        help_label.setStyleSheet("color: #888888; font-size: 11px;")
        controls_layout.addWidget(help_label)
        
        layout.addLayout(controls_layout)
        
        # Preview widget
        self.preview = PreviewWidget()
        self.preview.save_requested.connect(self._save_image)
        layout.addWidget(self.preview)
    
    def _load_image(self):
        """Load an image file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择图片",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff *.webp);;所有文件 (*.*)"
        )
        
        if file_path:
            self._load_image_file(file_path)
    
    def _load_image_file(self, file_path: str):
        """Load an image from file path."""
        image = cv2.imread(file_path)
        
        if image is None:
            QMessageBox.warning(self, "错误", "无法加载图片文件")
            return
        
        self._current_image_path = file_path
        self._current_original = image
        self._current_processed = None
        
        self.preview.set_original(image)
        self.preview.set_processed(None)
        self.process_btn.setEnabled(True)
    
    def _process_image(self):
        """Process the loaded image."""
        if self._current_original is None:
            return
        
        # Get settings from parent (MainWindow)
        main_window = self.window()
        if hasattr(main_window, 'get_processing_settings'):
            settings = main_window.get_processing_settings()
        else:
            settings = {'method': 'simple', 'factor': 3.0, 'blocks': 20}
        
        # Process image
        try:
            processed = self.image_processor.process_array(
                self._current_original,
                method=settings.get('method', 'simple'),
                factor=settings.get('factor', 3.0),
                blocks=settings.get('blocks', 20)
            )
            
            self._current_processed = processed
            self.preview.set_processed(processed)
            
            # Count faces
            face_count = self.image_processor.get_face_count(self._current_original)
            QMessageBox.information(self, "处理完成", f"检测到并模糊了 {face_count} 个人脸")
            
        except Exception as e:
            QMessageBox.critical(self, "处理错误", f"处理图片时出错:\n{str(e)}")
    
    def _save_image(self):
        """Save the processed image."""
        if self._current_processed is None:
            return
        
        # Generate default filename
        if self._current_image_path:
            base, ext = os.path.splitext(self._current_image_path)
            default_name = f"{base}_blurred{ext}"
        else:
            default_name = "blurred_image.jpg"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存图片",
            default_name,
            "JPEG (*.jpg *.jpeg);;PNG (*.png);;BMP (*.bmp)"
        )
        
        if file_path:
            try:
                cv2.imwrite(file_path, self._current_processed)
                QMessageBox.information(self, "保存成功", f"图片已保存到:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "保存失败", f"保存图片时出错:\n{str(e)}")
    
    # Drag and drop support
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if len(urls) == 1:
                file_path = urls[0].toLocalFile()
                if self._is_image_file(file_path):
                    event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop event."""
        urls = event.mimeData().urls()
        if len(urls) == 1:
            file_path = urls[0].toLocalFile()
            self._load_image_file(file_path)
    
    def _is_image_file(self, file_path: str) -> bool:
        """Check if file is an image."""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp']
    
    def update_settings(self, method: str, factor: float, blocks: int):
        """Update processing settings from external source."""
        # Settings are fetched dynamically when processing
        pass
