"""Camera real-time processing tab."""

import cv2
import numpy as np
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QComboBox, QMessageBox, QGraphicsView,
    QGraphicsScene, QGraphicsPixmapItem
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QImage

from face_blur_gui.core.camera_thread import CameraThread


class CameraTab(QWidget):
    """Tab for real-time camera face blurring."""
    
    def __init__(self, camera_thread: CameraThread, parent=None):
        super().__init__(parent)
        self.camera_thread = camera_thread
        self._is_running = False
        self._init_ui()
        
        # Connect signals
        self.camera_thread.frame_ready.connect(self._update_frame)
        self.camera_thread.fps_updated.connect(self._update_fps)
        self.camera_thread.error_occurred.connect(self._on_error)
        
        # Timer for updating UI
        self._frame_buffer = None
    
    def _init_ui(self):
        """Initialize the UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        # Device selection
        controls_layout.addWidget(QLabel("摄像头设备:"))
        self.device_combo = QComboBox()
        self._populate_devices()
        controls_layout.addWidget(self.device_combo)
        
        controls_layout.addStretch()
        
        # Start/Stop button
        self.start_btn = QPushButton("▶ 开启摄像头")
        self.start_btn.setCheckable(True)
        self.start_btn.clicked.connect(self._toggle_camera)
        controls_layout.addWidget(self.start_btn)
        
        # Screenshot button
        self.screenshot_btn = QPushButton("📷 截图")
        self.screenshot_btn.setEnabled(False)
        self.screenshot_btn.clicked.connect(self._take_screenshot)
        controls_layout.addWidget(self.screenshot_btn)
        
        layout.addLayout(controls_layout)
        
        # Video display using QGraphicsView for better performance
        self.graphics_view = QGraphicsView()
        self.graphics_view.setStyleSheet("background-color: #1e1e1e; border: 1px solid #3d3d3d;")
        self.graphics_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.scene = QGraphicsScene()
        self.graphics_view.setScene(self.scene)
        
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene.addItem(self.pixmap_item)
        
        # Set fixed aspect ratio
        self.graphics_view.setMinimumSize(640, 480)
        
        layout.addWidget(self.graphics_view)
        
        # Status bar
        status_layout = QHBoxLayout()
        
        self.fps_label = QLabel("FPS: --")
        status_layout.addWidget(self.fps_label)
        
        status_layout.addStretch()
        
        self.status_label = QLabel("摄像头未开启")
        self.status_label.setStyleSheet("color: #888888;")
        status_layout.addWidget(self.status_label)
        
        layout.addLayout(status_layout)
    
    def _populate_devices(self):
        """Populate available camera devices."""
        self.device_combo.addItem("默认摄像头 (0)", 0)
        self.device_combo.addItem("摄像头 1", 1)
        self.device_combo.addItem("摄像头 2", 2)
    
    def _toggle_camera(self):
        """Toggle camera on/off."""
        if self.start_btn.isChecked():
            self._start_camera()
        else:
            self._stop_camera()
    
    def _start_camera(self):
        """Start the camera."""
        device_id = self.device_combo.currentData()
        self.camera_thread.device_id = device_id
        
        try:
            self.camera_thread.start()
            self._is_running = True
            self.start_btn.setText("⏹ 关闭摄像头")
            self.start_btn.setChecked(True)
            self.screenshot_btn.setEnabled(True)
            self.device_combo.setEnabled(False)
            self.status_label.setText("摄像头运行中")
            self.status_label.setStyleSheet("color: #28a745;")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法启动摄像头:\n{str(e)}")
            self.start_btn.setChecked(False)
    
    def _stop_camera(self):
        """Stop the camera."""
        self.camera_thread.stop()
        self._is_running = False
        self.start_btn.setText("▶ 开启摄像头")
        self.start_btn.setChecked(False)
        self.screenshot_btn.setEnabled(False)
        self.device_combo.setEnabled(True)
        self.status_label.setText("摄像头已关闭")
        self.status_label.setStyleSheet("color: #888888;")
        self.fps_label.setText("FPS: --")
        
        # Clear display
        self.pixmap_item.setPixmap(QPixmap())
    
    def _update_frame(self, frame: np.ndarray):
        """Update the video frame display."""
        self._frame_buffer = frame
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        
        # Create QImage and QPixmap
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        # Scale to fit view
        view_rect = self.graphics_view.viewport().rect()
        scaled_pixmap = pixmap.scaled(
            view_rect.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        
        self.pixmap_item.setPixmap(scaled_pixmap)
        
        # Center the item
        self.pixmap_item.setPos(
            (view_rect.width() - scaled_pixmap.width()) / 2,
            (view_rect.height() - scaled_pixmap.height()) / 2
        )
    
    def _update_fps(self, fps: float):
        """Update FPS display."""
        self.fps_label.setText(f"FPS: {fps:.1f}")
    
    def _on_error(self, message: str):
        """Handle camera errors."""
        QMessageBox.critical(self, "摄像头错误", message)
        self._stop_camera()
    
    def _take_screenshot(self):
        """Take a screenshot of the current frame."""
        if self._frame_buffer is None:
            return
        
        from PyQt6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存截图",
            "screenshot.png",
            "PNG (*.png);;JPEG (*.jpg)"
        )
        
        if file_path:
            try:
                cv2.imwrite(file_path, self._frame_buffer)
                QMessageBox.information(self, "截图保存", f"截图已保存到:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "保存失败", f"保存截图时出错:\n{str(e)}")
    
    def update_settings(self, method: str, factor: float, blocks: int):
        """Update camera processing settings."""
        self.camera_thread.update_settings(
            method=method,
            factor=factor,
            blocks=blocks
        )
    
    def closeEvent(self, event):
        """Handle tab close event."""
        if self._is_running:
            self._stop_camera()
        super().closeEvent(event)
