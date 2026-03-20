"""Main application window."""

import os
import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QSplitter, QMessageBox, QLabel, QStatusBar
)
from PyQt6.QtCore import Qt

# Import core modules
from face_blur_gui.core.face_detector import FaceDetector
from face_blur_gui.core.image_processor import ImageProcessor
from face_blur_gui.core.video_processor import VideoProcessor
from face_blur_gui.core.camera_thread import CameraThread

# Import GUI modules
from face_blur_gui.gui.settings_panel import SettingsPanel
from face_blur_gui.gui.image_tab import ImageTab
from face_blur_gui.gui.video_tab import VideoTab
from face_blur_gui.gui.camera_tab import CameraTab
from face_blur_gui.gui.batch_tab import BatchTab
from face_blur_gui.gui.styles import DARK_STYLESHEET


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("人脸模糊处理工具")
        self.setMinimumSize(1200, 800)
        
        # Initialize components
        self._init_core()
        self._init_ui()
        self._connect_signals()
        
        # Apply dark theme
        self.setStyleSheet(DARK_STYLESHEET)
    
    def _init_core(self):
        """Initialize core processing components."""
        # Get the path to the face detector model
        # Model is in opencv-face-blurring/face_detector
        current_dir = os.path.dirname(os.path.abspath(__file__))
        gui_dir = os.path.dirname(current_dir)  # face_blur_gui
        project_dir = os.path.dirname(gui_dir)   # opencv-face-blurring
        model_path = os.path.join(project_dir, "face_detector")
        
        # Check if model exists
        if not os.path.exists(model_path):
            # Try alternative path (running from project root)
            model_path = os.path.join(os.getcwd(), "face_detector")
        
        if not os.path.exists(model_path):
            QMessageBox.critical(
                None,
                "模型文件缺失",
                f"找不到人脸检测模型文件。\n期望路径: {model_path}\n\n"
                "请确保 face_detector 目录包含:\n"
                "- deploy.prototxt\n"
                "- res10_300x300_ssd_iter_140000.caffemodel"
            )
            sys.exit(1)
        
        try:
            # Initialize face detector
            self.face_detector = FaceDetector(model_path, confidence=0.5)
            
            # Initialize processors
            self.image_processor = ImageProcessor(self.face_detector)
            self.video_processor = VideoProcessor(self.face_detector)
            self.camera_thread = CameraThread(self.face_detector, device_id=0)
            
        except Exception as e:
            QMessageBox.critical(
                None,
                "初始化错误",
                f"初始化处理组件时出错:\n{str(e)}"
            )
            sys.exit(1)
    
    def _init_ui(self):
        """Initialize the user interface."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - Settings
        self.settings_panel = SettingsPanel()
        splitter.addWidget(self.settings_panel)
        
        # Right panel - Tabs
        self.tabs = QTabWidget()
        
        # Create tabs
        self.image_tab = ImageTab(self.image_processor)
        self.tabs.addTab(self.image_tab, "📷 图片处理")
        
        self.video_tab = VideoTab(self.video_processor)
        self.tabs.addTab(self.video_tab, "🎬 视频处理")
        
        self.camera_tab = CameraTab(self.camera_thread)
        self.tabs.addTab(self.camera_tab, "🎥 实时摄像头")
        
        self.batch_tab = BatchTab(self.image_processor, self.video_processor)
        self.tabs.addTab(self.batch_tab, "📁 批量处理")
        
        splitter.addWidget(self.tabs)
        
        # Set splitter proportions
        splitter.setSizes([300, 900])
        
        main_layout.addWidget(splitter)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
        
        # Update status with model info
        self.status_bar.showMessage(f"模型已加载 | 设备: CPU")
    
    def _connect_signals(self):
        """Connect signals between components."""
        # Settings panel signals
        self.settings_panel.method_changed.connect(self._on_method_changed)
        self.settings_panel.factor_changed.connect(self._on_factor_changed)
        self.settings_panel.blocks_changed.connect(self._on_blocks_changed)
        self.settings_panel.confidence_changed.connect(self._on_confidence_changed)
        
        # Tab change signal
        self.tabs.currentChanged.connect(self._on_tab_changed)
    
    def _on_method_changed(self, method: str):
        """Handle blur method change."""
        self.camera_tab.update_settings(
            method=method,
            factor=self.settings_panel.get_factor(),
            blocks=self.settings_panel.get_blocks()
        )
        self.status_bar.showMessage(f"模糊方式: {'高斯模糊' if method == 'simple' else '像素化'}", 2000)
    
    def _on_factor_changed(self, factor: float):
        """Handle blur factor change."""
        self.camera_tab.update_settings(
            method=self.settings_panel.get_method(),
            factor=factor,
            blocks=self.settings_panel.get_blocks()
        )
    
    def _on_blocks_changed(self, blocks: int):
        """Handle pixel blocks change."""
        self.camera_tab.update_settings(
            method=self.settings_panel.get_method(),
            factor=self.settings_panel.get_factor(),
            blocks=blocks
        )
    
    def _on_confidence_changed(self, confidence: float):
        """Handle detection confidence change."""
        self.face_detector.set_confidence(confidence)
        self.status_bar.showMessage(f"检测置信度: {confidence:.2f}", 2000)
    
    def _on_tab_changed(self, index: int):
        """Handle tab change."""
        # Stop camera when switching away from camera tab
        if index != 2:  # Camera tab is at index 2
            if self.camera_thread.isRunning():
                self.camera_tab._stop_camera()
    
    def get_processing_settings(self) -> dict:
        """
        Get current processing settings.
        
        Returns:
            Dictionary with method, factor, and blocks
        """
        return {
            'method': self.settings_panel.get_method(),
            'factor': self.settings_panel.get_factor(),
            'blocks': self.settings_panel.get_blocks(),
            'confidence': self.settings_panel.get_confidence()
        }
    
    def closeEvent(self, event):
        """Handle application close."""
        # Stop camera if running
        if self.camera_thread.isRunning():
            self.camera_thread.stop()
        
        # Accept close event
        event.accept()
