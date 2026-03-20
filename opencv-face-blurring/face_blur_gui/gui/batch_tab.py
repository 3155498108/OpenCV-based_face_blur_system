"""Batch processing tab for multiple files."""

import os
import cv2
from typing import List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QFileDialog, QMessageBox, QLabel, QListWidget,
    QListWidgetItem, QProgressBar, QAbstractItemView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from face_blur_gui.core.image_processor import ImageProcessor
from face_blur_gui.core.video_processor import VideoProcessor


class BatchProcessor(QThread):
    """Thread for batch processing files."""
    
    file_started = pyqtSignal(str)      # Current file being processed
    file_finished = pyqtSignal(str, bool, str)  # File, success, message
    progress_updated = pyqtSignal(int)  # Overall progress
    finished_all = pyqtSignal(int, int) # Success count, total count
    
    def __init__(self, image_processor: ImageProcessor, 
                 video_processor: VideoProcessor,
                 files: List[str], output_dir: str,
                 method: str, factor: float, blocks: int):
        super().__init__()
        self.image_processor = image_processor
        self.video_processor = video_processor
        self.files = files
        self.output_dir = output_dir
        self.method = method
        self.factor = factor
        self.blocks = blocks
        self._is_running = True
    
    def run(self):
        """Process all files."""
        total = len(self.files)
        success_count = 0
        
        for i, file_path in enumerate(self.files):
            if not self._is_running:
                break
            
            self.file_started.emit(os.path.basename(file_path))
            
            try:
                # Determine if image or video
                ext = os.path.splitext(file_path)[1].lower()
                is_video = ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv']
                
                # Generate output path
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                if is_video:
                    output_path = os.path.join(self.output_dir, f"{base_name}_blurred.mp4")
                    # Note: Video processing would need to be synchronous here
                    # For simplicity, we skip videos in batch mode
                    success = False
                    message = "视频批处理暂不支持，请使用视频标签页"
                else:
                    output_path = os.path.join(self.output_dir, f"{base_name}_blurred{ext}")
                    
                    # Process image
                    result = self.image_processor.process(
                        file_path,
                        method=self.method,
                        factor=self.factor,
                        blocks=self.blocks
                    )
                    
                    if result is not None:
                        cv2.imwrite(output_path, result)
                        success = True
                        message = f"已保存到: {output_path}"
                        success_count += 1
                    else:
                        success = False
                        message = "无法加载图片"
                
                self.file_finished.emit(file_path, success, message)
                
            except Exception as e:
                self.file_finished.emit(file_path, False, str(e))
            
            # Update progress
            progress = int(((i + 1) / total) * 100)
            self.progress_updated.emit(progress)
        
        self.finished_all.emit(success_count, total)
    
    def stop(self):
        """Stop batch processing."""
        self._is_running = False
        self.wait(1000)


class BatchTab(QWidget):
    """Tab for batch processing multiple files."""
    
    def __init__(self, image_processor: ImageProcessor, 
                 video_processor: VideoProcessor, parent=None):
        super().__init__(parent)
        self.image_processor = image_processor
        self.video_processor = video_processor
        self._files = []
        self._batch_thread = None
        self._init_ui()
        
        # Enable drag and drop
        self.setAcceptDrops(True)
    
    def _init_ui(self):
        """Initialize the UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # File list controls
        list_controls = QHBoxLayout()
        
        list_controls.addWidget(QLabel("文件列表:"))
        list_controls.addStretch()
        
        self.add_btn = QPushButton("➕ 添加文件")
        self.add_btn.clicked.connect(self._add_files)
        list_controls.addWidget(self.add_btn)
        
        self.clear_btn = QPushButton("🗑 清空")
        self.clear_btn.clicked.connect(self._clear_files)
        list_controls.addWidget(self.clear_btn)
        
        layout.addLayout(list_controls)
        
        # File list
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.file_list.setAlternatingRowColors(True)
        self.file_list.setStyleSheet("""
            QListWidget {
                background-color: #1e1e1e;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #2b2b2b;
            }
            QListWidget::item:alternate {
                background-color: #252525;
            }
        """)
        layout.addWidget(self.file_list)
        
        # Status
        status_layout = QHBoxLayout()
        
        self.count_label = QLabel("共 0 个文件")
        status_layout.addWidget(self.count_label)
        
        status_layout.addStretch()
        
        self.current_file_label = QLabel("")
        self.current_file_label.setStyleSheet("color: #0078d4;")
        status_layout.addWidget(self.current_file_label)
        
        layout.addLayout(status_layout)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Control buttons
        controls_layout = QHBoxLayout()
        controls_layout.addStretch()
        
        self.process_btn = QPushButton("▶ 开始批量处理")
        self.process_btn.setEnabled(False)
        self.process_btn.clicked.connect(self._start_batch)
        controls_layout.addWidget(self.process_btn)
        
        self.cancel_btn = QPushButton("⏹ 取消")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_batch)
        controls_layout.addWidget(self.cancel_btn)
        
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
    
    def _add_files(self):
        """Add files to the batch list."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择图片",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff);;所有文件 (*.*)"
        )
        
        for path in file_paths:
            if path not in self._files:
                self._files.append(path)
                item = QListWidgetItem(os.path.basename(path))
                item.setToolTip(path)
                self.file_list.addItem(item)
        
        self._update_count()
    
    def _clear_files(self):
        """Clear all files from the list."""
        self._files.clear()
        self.file_list.clear()
        self._update_count()
    
    def _update_count(self):
        """Update the file count label."""
        count = len(self._files)
        self.count_label.setText(f"共 {count} 个文件")
        self.process_btn.setEnabled(count > 0)
    
    def _start_batch(self):
        """Start batch processing."""
        if not self._files:
            return
        
        # Select output directory
        output_dir = QFileDialog.getExistingDirectory(
            self,
            "选择输出目录",
            ""
        )
        
        if not output_dir:
            return
        
        # Get settings
        main_window = self.window()
        if hasattr(main_window, 'get_processing_settings'):
            settings = main_window.get_processing_settings()
        else:
            settings = {'method': 'simple', 'factor': 3.0, 'blocks': 20}
        
        # Update UI
        self.process_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.add_btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        
        # Create and start batch thread
        self._batch_thread = BatchProcessor(
            self.image_processor,
            self.video_processor,
            self._files,
            output_dir,
            settings.get('method', 'simple'),
            settings.get('factor', 3.0),
            settings.get('blocks', 20)
        )
        
        self._batch_thread.file_started.connect(self._on_file_started)
        self._batch_thread.file_finished.connect(self._on_file_finished)
        self._batch_thread.progress_updated.connect(self._update_progress)
        self._batch_thread.finished_all.connect(self._on_batch_finished)
        
        self._batch_thread.start()
    
    def _cancel_batch(self):
        """Cancel batch processing."""
        if self._batch_thread and self._batch_thread.isRunning():
            self._batch_thread.stop()
            self.current_file_label.setText("正在取消...")
    
    def _on_file_started(self, filename: str):
        """Handle file processing start."""
        self.current_file_label.setText(f"正在处理: {filename}")
    
    def _on_file_finished(self, file_path: str, success: bool, message: str):
        """Handle file processing completion."""
        # Find and update the item in the list
        for i in range(self.file_list.count()):
            item = self.file_list.item(i)
            if item.toolTip() == file_path:
                if success:
                    item.setText(f"✓ {item.text()}")
                    item.setForeground(Qt.GlobalColor.green)
                else:
                    item.setText(f"✗ {item.text()}")
                    item.setForeground(Qt.GlobalColor.red)
                break
    
    def _update_progress(self, progress: int):
        """Update progress bar."""
        self.progress_bar.setValue(progress)
    
    def _on_batch_finished(self, success_count: int, total: int):
        """Handle batch processing completion."""
        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.add_btn.setEnabled(True)
        self.clear_btn.setEnabled(True)
        self.current_file_label.setText("")
        
        QMessageBox.information(
            self,
            "批量处理完成",
            f"处理完成!\n成功: {success_count}/{total}"
        )
        
        self._batch_thread = None
    
    # Drag and drop support
    def dragEnterEvent(self, event):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event):
        """Handle drop event."""
        urls = event.mimeData().urls()
        
        for url in urls:
            file_path = url.toLocalFile()
            if os.path.isfile(file_path):
                ext = os.path.splitext(file_path)[1].lower()
                if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp']:
                    if file_path not in self._files:
                        self._files.append(file_path)
                        item = QListWidgetItem(os.path.basename(file_path))
                        item.setToolTip(file_path)
                        self.file_list.addItem(item)
        
        self._update_count()
