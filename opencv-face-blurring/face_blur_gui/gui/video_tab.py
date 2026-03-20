"""Video processing tab."""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QFileDialog, QMessageBox, QLabel, QProgressBar
)
from PyQt6.QtCore import Qt, QThread

from face_blur_gui.core.video_processor import VideoProcessor


class VideoTab(QWidget):
    """Tab for processing videos."""
    
    def __init__(self, video_processor: VideoProcessor, parent=None):
        super().__init__(parent)
        self.video_processor = video_processor
        self._current_video_path = None
        self._is_processing = False
        self._init_ui()
        
        # Connect signals
        self.video_processor.progress_updated.connect(self._update_progress)
        self.video_processor.finished.connect(self._on_finished)
    
    def _init_ui(self):
        """Initialize the UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # File selection
        file_layout = QHBoxLayout()
        
        self.file_label = QLabel("未选择视频文件")
        self.file_label.setStyleSheet("color: #888888;")
        file_layout.addWidget(self.file_label)
        
        file_layout.addStretch()
        
        self.select_btn = QPushButton("📁 选择视频")
        self.select_btn.clicked.connect(self._select_video)
        file_layout.addWidget(self.select_btn)
        
        layout.addLayout(file_layout)
        
        # Separator
        layout.addSpacing(20)
        
        # Status section
        status_layout = QVBoxLayout()
        
        self.status_label = QLabel("准备就绪")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        status_layout.addWidget(self.progress_bar)
        
        layout.addLayout(status_layout)
        
        # Control buttons
        controls_layout = QHBoxLayout()
        controls_layout.addStretch()
        
        self.process_btn = QPushButton("▶ 开始处理")
        self.process_btn.setEnabled(False)
        self.process_btn.clicked.connect(self._start_processing)
        controls_layout.addWidget(self.process_btn)
        
        self.cancel_btn = QPushButton("⏹ 取消")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_processing)
        controls_layout.addWidget(self.cancel_btn)
        
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        # Add stretch to push everything to top
        layout.addStretch()
    
    def _select_video(self):
        """Select a video file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择视频",
            "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv *.wmv);;所有文件 (*.*)"
        )
        
        if file_path:
            self._current_video_path = file_path
            self.file_label.setText(os.path.basename(file_path))
            self.file_label.setStyleSheet("color: #ffffff;")
            self.process_btn.setEnabled(True)
            self.status_label.setText('点击"开始处理"按钮开始')
            self.progress_bar.setValue(0)
    
    def _start_processing(self):
        """Start video processing."""
        if not self._current_video_path:
            return
        
        # Get output path
        base, ext = os.path.splitext(self._current_video_path)
        default_output = f"{base}_blurred.mp4"
        
        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存处理后的视频",
            default_output,
            "MP4 (*.mp4);;AVI (*.avi)"
        )
        
        if not output_path:
            return
        
        # Get settings
        main_window = self.window()
        if hasattr(main_window, 'get_processing_settings'):
            settings = main_window.get_processing_settings()
        else:
            settings = {'method': 'simple', 'factor': 3.0, 'blocks': 20}
        
        # Update UI
        self._is_processing = True
        self.process_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.select_btn.setEnabled(False)
        self.status_label.setText("正在处理...")
        self.progress_bar.setValue(0)
        
        # Start processing in the video processor's thread
        # Note: VideoProcessor should be moved to a QThread
        self.video_processor.process_video(
            self._current_video_path,
            output_path,
            method=settings.get('method', 'simple'),
            factor=settings.get('factor', 3.0),
            blocks=settings.get('blocks', 20)
        )
    
    def _cancel_processing(self):
        """Cancel video processing."""
        if self._is_processing:
            self.video_processor.stop()
            self.status_label.setText("正在取消...")
    
    def _update_progress(self, progress: int):
        """Update progress bar."""
        self.progress_bar.setValue(progress)
    
    def _on_finished(self, success: bool, message: str):
        """Handle processing completion."""
        self._is_processing = False
        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.select_btn.setEnabled(True)
        
        if success:
            self.status_label.setText("处理完成!")
            self.progress_bar.setValue(100)
            QMessageBox.information(self, "完成", message)
        else:
            self.status_label.setText(f"处理失败: {message}")
            QMessageBox.warning(self, "处理失败", message)
