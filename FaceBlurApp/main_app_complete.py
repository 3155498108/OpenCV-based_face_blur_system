"""
人脸模糊虚拟摄像头 - 完整版应用程序
集成直播、微信、钉钉、腾讯会议等软件支持
同时支持图片处理、视频处理、批量处理功能
"""

import sys
import os
import cv2
import numpy as np
import threading
import time
from pathlib import Path

# PyQt6导入
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSlider, QCheckBox, QGroupBox,
    QTabWidget, QFileDialog, QMessageBox, QSpinBox, QDoubleSpinBox,
    QStatusBar, QProgressBar, QTextEdit, QSplitter, QFrame,
    QSystemTrayIcon, QMenu, QStyle, QListWidget, QListWidgetItem,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject, QThread, QSize
from PyQt6.QtGui import QImage, QPixmap, QIcon, QAction, QFont, QDragEnterEvent, QDropEvent

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'opencv-face-blurring'))

# 人脸模糊算法
def anonymize_face_simple(image, factor=3.0):
    (h, w) = image.shape[:2]
    kW = int(w / factor)
    kH = int(h / factor)
    if kW % 2 == 0: kW -= 1
    if kH % 2 == 0: kH -= 1
    kW = max(kW, 3)
    kH = max(kH, 3)
    return cv2.GaussianBlur(image, (kW, kH), 0)

def anonymize_face_pixelate(image, blocks=20):
    (h, w) = image.shape[:2]
    xSteps = np.linspace(0, w, blocks + 1, dtype="int")
    ySteps = np.linspace(0, h, blocks + 1, dtype="int")
    result = image.copy()
    for i in range(1, len(ySteps)):
        for j in range(1, len(xSteps)):
            startX, startY = xSteps[j - 1], ySteps[i - 1]
            endX, endY = xSteps[j], ySteps[i]
            roi = result[startY:endY, startX:endX]
            (B, G, R) = [int(x) for x in cv2.mean(roi)[:3]]
            cv2.rectangle(result, (startX, startY), (endX, endY), (B, G, R), -1)
    return result


class CameraThread(QThread):
    """摄像头采集线程"""
    frame_ready = pyqtSignal(np.ndarray)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, device_id=0, width=1280, height=720, fps=30):
        super().__init__()
        self.device_id = device_id
        self.width = width
        self.height = height
        self.fps = fps
        self.running = False
        self.cap = None
        
    def run(self):
        self.cap = cv2.VideoCapture(self.device_id)
        if not self.cap.isOpened():
            self.error_occurred.emit(f"无法打开摄像头设备 {self.device_id}")
            return
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)
        self.running = True
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                self.frame_ready.emit(frame)
            time.sleep(1.0 / self.fps)
    
    def stop(self):
        self.running = False
        self.wait(1000)
        if self.cap:
            self.cap.release()


class FaceDetector:
    """人脸检测器"""
    def __init__(self, model_dir="face_detector"):
        self.model_dir = model_dir
        self.net = None
        self.confidence_threshold = 0.5
        self._load_model()
    
    def _load_model(self):
        possible_paths = [
            self.model_dir,
            os.path.join(os.path.dirname(__file__), '..', 'opencv-face-blurring', 'face_detector'),
            os.path.join(os.path.dirname(__file__), 'face_detector'),
            'face_detector',
            os.path.join(os.path.dirname(sys.executable), 'face_detector'),
        ]
        
        for path in possible_paths:
            prototxt = os.path.join(path, "deploy.prototxt")
            weights = os.path.join(path, "res10_300x300_ssd_iter_140000.caffemodel")
            if os.path.exists(prototxt) and os.path.exists(weights):
                self.net = cv2.dnn.readNet(prototxt, weights)
                return
        
        raise FileNotFoundError("找不到人脸检测模型文件")
    
    def detect(self, frame):
        if self.net is None:
            return []
        (h, w) = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(frame, 1.0, (300, 300), (104.0, 177.0, 123.0))
        self.net.setInput(blob)
        detections = self.net.forward()
        faces = []
        for i in range(0, detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > self.confidence_threshold:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (startX, startY, endX, endY) = box.astype("int")
                startX, startY = max(0, startX), max(0, startY)
                endX, endY = min(w, endX), min(h, endY)
                faces.append((startX, startY, endX, endY))
        return faces


class ImageProcessor:
    """图片处理器"""
    def __init__(self, detector):
        self.detector = detector
    
    def process(self, image_path, method="simple", factor=3.0, blocks=20):
        image = cv2.imread(image_path)
        if image is None:
            return None
        return self.process_array(image, method, factor, blocks)
    
    def process_array(self, image, method="simple", factor=3.0, blocks=20):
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


class VideoProcessorThread(QThread):
    """视频处理线程"""
    progress_update = pyqtSignal(int)
    frame_processed = pyqtSignal(np.ndarray)
    finished_signal = pyqtSignal(bool, str)
    
    def __init__(self, input_path, output_path, detector, method="simple", factor=3.0, blocks=20):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.detector = detector
        self.method = method
        self.factor = factor
        self.blocks = blocks
        self.running = False
    
    def run(self):
        self.running = True
        try:
            cap = cv2.VideoCapture(self.input_path)
            if not cap.isOpened():
                self.finished_signal.emit(False, "无法打开视频文件")
                return
            
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(self.output_path, fourcc, fps, (width, height))
            
            frame_count = 0
            while self.running:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 处理帧
                result = frame.copy()
                faces = self.detector.detect(frame)
                for (startX, startY, endX, endY) in faces:
                    face = result[startY:endY, startX:endX]
                    if self.method == "simple":
                        face = anonymize_face_simple(face, self.factor)
                    else:
                        face = anonymize_face_pixelate(face, self.blocks)
                    result[startY:endY, startX:endX] = face
                
                out.write(result)
                frame_count += 1
                
                if total_frames > 0:
                    progress = int((frame_count / total_frames) * 100)
                    self.progress_update.emit(progress)
                
                # 每10帧发送预览
                if frame_count % 10 == 0:
                    self.frame_processed.emit(result)
            
            cap.release()
            out.release()
            
            if self.running:
                self.finished_signal.emit(True, "视频处理完成")
            else:
                self.finished_signal.emit(False, "处理已取消")
                
        except Exception as e:
            self.finished_signal.emit(False, str(e))
    
    def stop(self):
        self.running = False


class BatchProcessorThread(QThread):
    """批量处理线程"""
    progress_update = pyqtSignal(int, int, str)  # current, total, filename
    file_finished = pyqtSignal(str, bool, str)  # filename, success, message
    finished_signal = pyqtSignal(bool, str)
    
    def __init__(self, file_list, output_dir, detector, method="simple", factor=3.0, blocks=20):
        super().__init__()
        self.file_list = file_list
        self.output_dir = output_dir
        self.detector = detector
        self.method = method
        self.factor = factor
        self.blocks = blocks
        self.running = False
    
    def run(self):
        self.running = True
        total = len(self.file_list)
        
        for i, file_path in enumerate(self.file_list):
            if not self.running:
                self.finished_signal.emit(False, "批量处理已取消")
                return
            
            filename = os.path.basename(file_path)
            self.progress_update.emit(i + 1, total, filename)
            
            try:
                ext = os.path.splitext(filename)[1].lower()
                output_path = os.path.join(self.output_dir, f"blurred_{filename}")
                
                if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                    # 处理图片
                    image = cv2.imread(file_path)
                    if image is not None:
                        result = image.copy()
                        faces = self.detector.detect(image)
                        for (startX, startY, endX, endY) in faces:
                            face = result[startY:endY, startX:endX]
                            if self.method == "simple":
                                face = anonymize_face_simple(face, self.factor)
                            else:
                                face = anonymize_face_pixelate(face, self.blocks)
                            result[startY:endY, startX:endX] = face
                        cv2.imwrite(output_path, result)
                        self.file_finished.emit(filename, True, "处理成功")
                    else:
                        self.file_finished.emit(filename, False, "无法读取图片")
                else:
                    self.file_finished.emit(filename, False, "不支持的文件格式")
                    
            except Exception as e:
                self.file_finished.emit(filename, False, str(e))
        
        self.finished_signal.emit(True, f"批量处理完成，共处理 {total} 个文件")
    
    def stop(self):
        self.running = False


class VirtualCameraWorker(QThread):
    """虚拟摄像头工作线程 - 使用OBS方案"""
    status_update = pyqtSignal(str)
    
    def __init__(self, width=1280, height=720, fps=30):
        super().__init__()
        self.width = width
        self.height = height
        self.fps = fps
        self.running = False
        self.current_frame = None
        self.frame_lock = threading.Lock()
        self.use_pyvirtualcam = False
        self.obs_window_name = "FaceBlur Virtual Camera"
        
    def update_frame(self, frame):
        with self.frame_lock:
            self.current_frame = frame.copy() if frame is not None else None
    
    def check_pyvirtualcam(self):
        try:
            import pyvirtualcam
            return True
        except ImportError:
            return False
    
    def run(self):
        # 尝试使用pyvirtualcam
        if self.check_pyvirtualcam():
            self._run_pyvirtualcam()
        else:
            self._run_obs_mode()
    
    def _run_pyvirtualcam(self):
        try:
            import pyvirtualcam
            with pyvirtualcam.Camera(width=self.width, height=self.height, fps=self.fps) as cam:
                self.status_update.emit(f"虚拟摄像头已启动: {cam.device}")
                self.running = True
                while self.running:
                    with self.frame_lock:
                        if self.current_frame is not None:
                            rgb_frame = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)
                            if rgb_frame.shape[:2] != (self.height, self.width):
                                rgb_frame = cv2.resize(rgb_frame, (self.width, self.height))
                            cam.send(rgb_frame)
                    cam.sleep_until_next_frame()
        except Exception as e:
            self.status_update.emit(f"pyvirtualcam错误: {str(e)}，切换到OBS模式")
            self._run_obs_mode()
    
    def _run_obs_mode(self):
        """OBS模式 - 创建预览窗口供OBS捕获"""
        self.status_update.emit("OBS模式: 请使用OBS窗口捕获此窗口")
        self.running = True
        
        cv2.namedWindow(self.obs_window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.obs_window_name, self.width, self.height)
        
        while self.running:
            with self.frame_lock:
                if self.current_frame is not None:
                    display_frame = cv2.resize(self.current_frame, (self.width, self.height))
                    # 添加提示文字
                    cv2.putText(display_frame, "OBS Window Capture This", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(display_frame, "Press Q to stop", (10, 70),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.imshow(self.obs_window_name, display_frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cv2.destroyWindow(self.obs_window_name)
    
    def stop(self):
        self.running = False
        self.wait(2000)


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("人脸模糊工具 - 完整版")
        self.setMinimumSize(1400, 900)
        
        self.camera_thread = None
        self.face_detector = None
        self.virtual_camera = None
        self.video_processor = None
        self.batch_processor = None
        self.image_processor = None
        
        self.current_frame = None
        self.processed_frame = None
        self.blur_method = "simple"
        self.blur_factor = 3.0
        self.pixel_blocks = 20
        self.confidence_threshold = 0.5
        self.enable_blur = True
        
        self._init_ui()
        self._init_detector()
        self._setup_timer()
        
    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # 创建标签页
        self.tabs = QTabWidget()
        
        # 实时摄像头标签页
        self.camera_tab = self._create_camera_tab()
        self.tabs.addTab(self.camera_tab, "📷 实时摄像头")
        
        # 图片处理标签页
        self.image_tab = self._create_image_tab()
        self.tabs.addTab(self.image_tab, "🖼️ 图片处理")
        
        # 视频处理标签页
        self.video_tab = self._create_video_tab()
        self.tabs.addTab(self.video_tab, "🎬 视频处理")
        
        # 批量处理标签页
        self.batch_tab = self._create_batch_tab()
        self.tabs.addTab(self.batch_tab, "📁 批量处理")
        
        layout.addWidget(self.tabs)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
        self.fps_label = QLabel("FPS: 0")
        self.status_bar.addPermanentWidget(self.fps_label)
    
    def _create_camera_tab(self):
        """创建实时摄像头标签页"""
        tab = QWidget()
        layout = QHBoxLayout(tab)
        
        # 左侧面板
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        
        # 摄像头设置
        cam_group = QGroupBox("📷 摄像头设置")
        cam_layout = QVBoxLayout(cam_group)
        
        device_layout = QHBoxLayout()
        device_layout.addWidget(QLabel("设备:"))
        self.device_combo = QComboBox()
        self._enumerate_cameras()
        device_layout.addWidget(self.device_combo)
        cam_layout.addLayout(device_layout)
        
        res_layout = QHBoxLayout()
        res_layout.addWidget(QLabel("分辨率:"))
        self.res_combo = QComboBox()
        self.res_combo.addItems(["640x480", "1280x720", "1920x1080"])
        self.res_combo.setCurrentIndex(1)
        res_layout.addWidget(self.res_combo)
        cam_layout.addLayout(res_layout)
        
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("▶ 启动摄像头")
        self.start_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold;")
        self.start_btn.clicked.connect(self._toggle_camera)
        btn_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("⏹ 停止")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_camera)
        btn_layout.addWidget(self.stop_btn)
        cam_layout.addLayout(btn_layout)
        
        left_layout.addWidget(cam_group)
        
        # 模糊设置
        blur_group = QGroupBox("🔒 模糊设置")
        blur_layout = QVBoxLayout(blur_group)
        
        self.enable_blur_cb = QCheckBox("启用人脸模糊")
        self.enable_blur_cb.setChecked(True)
        self.enable_blur_cb.stateChanged.connect(self._on_blur_enabled_changed)
        blur_layout.addWidget(self.enable_blur_cb)
        
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("方法:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["高斯模糊", "像素化"])
        self.method_combo.currentIndexChanged.connect(self._on_method_changed)
        method_layout.addWidget(self.method_combo)
        blur_layout.addLayout(method_layout)
        
        strength_layout = QHBoxLayout()
        strength_layout.addWidget(QLabel("强度:"))
        self.strength_slider = QSlider(Qt.Orientation.Horizontal)
        self.strength_slider.setRange(10, 100)
        self.strength_slider.setValue(30)
        self.strength_slider.valueChanged.connect(self._on_strength_changed)
        strength_layout.addWidget(self.strength_slider)
        self.strength_label = QLabel("3.0")
        strength_layout.addWidget(self.strength_label)
        blur_layout.addLayout(strength_layout)
        
        conf_layout = QHBoxLayout()
        conf_layout.addWidget(QLabel("检测阈值:"))
        self.conf_slider = QSlider(Qt.Orientation.Horizontal)
        self.conf_slider.setRange(10, 99)
        self.conf_slider.setValue(50)
        self.conf_slider.valueChanged.connect(self._on_confidence_changed)
        conf_layout.addWidget(self.conf_slider)
        self.conf_label = QLabel("0.5")
        conf_layout.addWidget(self.conf_label)
        blur_layout.addLayout(conf_layout)
        
        left_layout.addWidget(blur_group)
        
        # 虚拟摄像头
        vc_group = QGroupBox("📡 虚拟摄像头")
        vc_layout = QVBoxLayout(vc_group)
        
        self.vc_status = QLabel("状态: 未启动")
        self.vc_status.setStyleSheet("color: gray;")
        vc_layout.addWidget(self.vc_status)
        
        self.vc_btn = QPushButton("🔴 启动虚拟摄像头")
        self.vc_btn.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold;")
        self.vc_btn.clicked.connect(self._toggle_virtual_camera)
        vc_layout.addWidget(self.vc_btn)
        
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setMaximumHeight(150)
        help_text.setText(
            "虚拟摄像头使用说明:\n\n"
            "方式1 - pyvirtualcam:\n"
            "  pip install pyvirtualcam\n\n"
            "方式2 - OBS (推荐):\n"
            "  1. 启动虚拟摄像头\n"
            "  2. 在OBS中添加窗口捕获\n"
            "  3. 选择此程序的预览窗口\n"
            "  4. 启动OBS虚拟摄像头\n\n"
            "支持的软件: 微信、钉钉、腾讯会议、B站直播等"
        )
        vc_layout.addWidget(help_text)
        
        left_layout.addWidget(vc_group)
        left_layout.addStretch()
        
        layout.addWidget(left_panel)
        
        # 右侧预览
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        title = QLabel("🎥 实时预览")
        title.setFont(QFont("微软雅黑", 12, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(title)
        
        self.preview_label = QLabel()
        self.preview_label.setMinimumSize(960, 540)
        self.preview_label.setStyleSheet("background-color: #1a1a1a; border: 2px solid #333;")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setText("请点击'启动摄像头'开始预览")
        right_layout.addWidget(self.preview_label)
        
        self.info_label = QLabel("人脸数量: 0 | 处理方法: 高斯模糊 | 虚拟摄像头: 未启动")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.info_label)
        
        layout.addWidget(right_panel, 2)
        
        return tab
    
    def _create_image_tab(self):
        """创建图片处理标签页"""
        tab = QWidget()
        layout = QHBoxLayout(tab)
        
        # 左侧面板
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # 文件选择
        file_group = QGroupBox("📁 文件选择")
        file_layout = QVBoxLayout(file_group)
        
        self.image_path_label = QLabel("未选择文件")
        self.image_path_label.setWordWrap(True)
        file_layout.addWidget(self.image_path_label)
        
        select_btn = QPushButton("选择图片")
        select_btn.clicked.connect(self._select_image)
        file_layout.addWidget(select_btn)
        
        left_layout.addWidget(file_group)
        
        # 处理设置
        settings_group = QGroupBox("⚙️ 处理设置")
        settings_layout = QVBoxLayout(settings_group)
        
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("方法:"))
        self.image_method_combo = QComboBox()
        self.image_method_combo.addItems(["高斯模糊", "像素化"])
        method_layout.addWidget(self.image_method_combo)
        settings_layout.addLayout(method_layout)
        
        strength_layout = QHBoxLayout()
        strength_layout.addWidget(QLabel("强度:"))
        self.image_strength_slider = QSlider(Qt.Orientation.Horizontal)
        self.image_strength_slider.setRange(10, 100)
        self.image_strength_slider.setValue(30)
        strength_layout.addWidget(self.image_strength_slider)
        self.image_strength_label = QLabel("3.0")
        strength_layout.addWidget(self.image_strength_label)
        settings_layout.addLayout(strength_layout)
        
        self.image_strength_slider.valueChanged.connect(
            lambda v: self.image_strength_label.setText(f"{v/10.0:.1f}") if self.image_method_combo.currentIndex() == 0 
            else self.image_strength_label.setText(f"{max(5, min(50, int(60-v/2)))}")
        )
        
        left_layout.addWidget(settings_group)
        
        # 操作按钮
        process_btn = QPushButton("🔒 处理图片")
        process_btn.setStyleSheet("background-color: #007bff; color: white; font-weight: bold;")
        process_btn.clicked.connect(self._process_image)
        left_layout.addWidget(process_btn)
        
        save_btn = QPushButton("💾 保存结果")
        save_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold;")
        save_btn.clicked.connect(self._save_image)
        left_layout.addWidget(save_btn)
        
        left_layout.addStretch()
        layout.addWidget(left_panel)
        
        # 右侧预览
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 原图和结果对比
        compare_layout = QHBoxLayout()
        
        self.original_image_label = QLabel("原图")
        self.original_image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original_image_label.setMinimumSize(400, 400)
        self.original_image_label.setStyleSheet("background-color: #2a2a2a; border: 2px solid #444;")
        compare_layout.addWidget(self.original_image_label)
        
        self.result_image_label = QLabel("处理结果")
        self.result_image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_image_label.setMinimumSize(400, 400)
        self.result_image_label.setStyleSheet("background-color: #2a2a2a; border: 2px solid #444;")
        compare_layout.addWidget(self.result_image_label)
        
        right_layout.addLayout(compare_layout)
        
        self.image_info_label = QLabel("请选择图片进行处理")
        self.image_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.image_info_label)
        
        layout.addWidget(right_panel, 2)
        
        self.current_image = None
        self.processed_image = None
        
        return tab
    
    def _create_video_tab(self):
        """创建视频处理标签页"""
        tab = QWidget()
        layout = QHBoxLayout(tab)
        
        # 左侧面板
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # 文件选择
        file_group = QGroupBox("📁 文件选择")
        file_layout = QVBoxLayout(file_group)
        
        self.video_path_label = QLabel("未选择文件")
        self.video_path_label.setWordWrap(True)
        file_layout.addWidget(self.video_path_label)
        
        select_btn = QPushButton("选择视频")
        select_btn.clicked.connect(self._select_video)
        file_layout.addWidget(select_btn)
        
        left_layout.addWidget(file_group)
        
        # 处理设置
        settings_group = QGroupBox("⚙️ 处理设置")
        settings_layout = QVBoxLayout(settings_group)
        
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("方法:"))
        self.video_method_combo = QComboBox()
        self.video_method_combo.addItems(["高斯模糊", "像素化"])
        method_layout.addWidget(self.video_method_combo)
        settings_layout.addLayout(method_layout)
        
        strength_layout = QHBoxLayout()
        strength_layout.addWidget(QLabel("强度:"))
        self.video_strength_slider = QSlider(Qt.Orientation.Horizontal)
        self.video_strength_slider.setRange(10, 100)
        self.video_strength_slider.setValue(30)
        strength_layout.addWidget(self.video_strength_slider)
        self.video_strength_label = QLabel("3.0")
        strength_layout.addWidget(self.video_strength_label)
        settings_layout.addLayout(strength_layout)
        
        left_layout.addWidget(settings_group)
        
        # 进度条
        self.video_progress = QProgressBar()
        self.video_progress.setRange(0, 100)
        self.video_progress.setValue(0)
        left_layout.addWidget(self.video_progress)
        
        # 操作按钮
        self.video_process_btn = QPushButton("🔒 开始处理")
        self.video_process_btn.setStyleSheet("background-color: #007bff; color: white; font-weight: bold;")
        self.video_process_btn.clicked.connect(self._process_video)
        left_layout.addWidget(self.video_process_btn)
        
        self.video_stop_btn = QPushButton("⏹ 停止")
        self.video_stop_btn.setEnabled(False)
        self.video_stop_btn.clicked.connect(self._stop_video)
        left_layout.addWidget(self.video_stop_btn)
        
        left_layout.addStretch()
        layout.addWidget(left_panel)
        
        # 右侧预览
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        self.video_preview_label = QLabel("视频预览")
        self.video_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_preview_label.setMinimumSize(640, 480)
        self.video_preview_label.setStyleSheet("background-color: #2a2a2a; border: 2px solid #444;")
        right_layout.addWidget(self.video_preview_label)
        
        self.video_info_label = QLabel("请选择视频进行处理")
        self.video_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.video_info_label)
        
        layout.addWidget(right_panel, 2)
        
        self.current_video_path = None
        
        return tab
    
    def _create_batch_tab(self):
        """创建批量处理标签页"""
        tab = QWidget()
        layout = QHBoxLayout(tab)
        
        # 左侧面板
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # 文件列表
        file_group = QGroupBox("📁 文件列表")
        file_layout = QVBoxLayout(file_group)
        
        self.file_list_widget = QListWidget()
        self.file_list_widget.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        file_layout.addWidget(self.file_list_widget)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("添加文件")
        add_btn.clicked.connect(self._add_batch_files)
        btn_layout.addWidget(add_btn)
        
        clear_btn = QPushButton("清空列表")
        clear_btn.clicked.connect(self.file_list_widget.clear)
        btn_layout.addWidget(clear_btn)
        
        file_layout.addLayout(btn_layout)
        left_layout.addWidget(file_group)
        
        # 输出目录
        output_group = QGroupBox("📂 输出目录")
        output_layout = QVBoxLayout(output_group)
        
        self.output_dir_label = QLabel("未选择")
        self.output_dir_label.setWordWrap(True)
        output_layout.addWidget(self.output_dir_label)
        
        select_output_btn = QPushButton("选择输出目录")
        select_output_btn.clicked.connect(self._select_output_dir)
        output_layout.addWidget(select_output_btn)
        
        left_layout.addWidget(output_group)
        
        # 处理设置
        settings_group = QGroupBox("⚙️ 处理设置")
        settings_layout = QVBoxLayout(settings_group)
        
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("方法:"))
        self.batch_method_combo = QComboBox()
        self.batch_method_combo.addItems(["高斯模糊", "像素化"])
        method_layout.addWidget(self.batch_method_combo)
        settings_layout.addLayout(method_layout)
        
        left_layout.addWidget(settings_group)
        
        # 进度
        self.batch_progress = QProgressBar()
        left_layout.addWidget(self.batch_progress)
        
        # 操作按钮
        self.batch_process_btn = QPushButton("🔒 开始批量处理")
        self.batch_process_btn.setStyleSheet("background-color: #007bff; color: white; font-weight: bold;")
        self.batch_process_btn.clicked.connect(self._process_batch)
        left_layout.addWidget(self.batch_process_btn)
        
        self.batch_stop_btn = QPushButton("⏹ 停止")
        self.batch_stop_btn.setEnabled(False)
        self.batch_stop_btn.clicked.connect(self._stop_batch)
        left_layout.addWidget(self.batch_stop_btn)
        
        left_layout.addStretch()
        layout.addWidget(left_panel)
        
        # 右侧结果表格
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        self.batch_result_table = QTableWidget()
        self.batch_result_table.setColumnCount(3)
        self.batch_result_table.setHorizontalHeaderLabels(["文件名", "状态", "消息"])
        self.batch_result_table.horizontalHeader().setStretchLastSection(True)
        right_layout.addWidget(self.batch_result_table)
        
        layout.addWidget(right_panel, 2)
        
        self.batch_files = []
        self.output_dir = None
        
        return tab
    
    def _enumerate_cameras(self):
        self.device_combo.clear()
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                self.device_combo.addItem(f"摄像头 {i}", i)
                cap.release()
        if self.device_combo.count() == 0:
            self.device_combo.addItem("未检测到摄像头", -1)
    
    def _init_detector(self):
        try:
            self.face_detector = FaceDetector()
            self.image_processor = ImageProcessor(self.face_detector)
            self.status_bar.showMessage("人脸检测模型加载成功")
        except Exception as e:
            self.status_bar.showMessage(f"模型加载失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"人脸检测模型加载失败:\n{str(e)}")
    
    def _setup_timer(self):
        self.fps_timer = QTimer()
        self.fps_timer.timeout.connect(self._update_fps)
        self.fps_timer.start(1000)
        self.frame_count = 0
        self.last_fps = 0
    
    # ===== 摄像头功能 =====
    def _toggle_camera(self):
        if self.camera_thread is None or not self.camera_thread.isRunning():
            self._start_camera()
        else:
            self._stop_camera()
    
    def _start_camera(self):
        device_id = self.device_combo.currentData()
        if device_id == -1:
            QMessageBox.warning(self, "警告", "未检测到可用的摄像头设备")
            return
        res_text = self.res_combo.currentText()
        width, height = map(int, res_text.split("x"))
        self.camera_thread = CameraThread(device_id, width, height)
        self.camera_thread.frame_ready.connect(self._on_frame_ready)
        self.camera_thread.error_occurred.connect(self._on_camera_error)
        self.camera_thread.start()
        self.start_btn.setText("⏸ 暂停")
        self.start_btn.setStyleSheet("background-color: #ffc107; color: black;")
        self.stop_btn.setEnabled(True)
    
    def _stop_camera(self):
        if self.camera_thread:
            self.camera_thread.stop()
            self.camera_thread = None
        self.start_btn.setText("▶ 启动摄像头")
        self.start_btn.setStyleSheet("background-color: #28a745; color: white;")
        self.stop_btn.setEnabled(False)
        self.preview_label.setText("请点击'启动摄像头'开始预览")
    
    def _on_frame_ready(self, frame):
        self.current_frame = frame
        self.frame_count += 1
        if self.enable_blur and self.face_detector:
            processed = self._process_frame(frame)
        else:
            processed = frame.copy()
        self.processed_frame = processed
        if self.virtual_camera and self.virtual_camera.running:
            self.virtual_camera.update_frame(processed)
        self._update_preview(processed)
    
    def _process_frame(self, frame):
        result = frame.copy()
        if self.face_detector is None:
            return result
        faces = self.face_detector.detect(frame)
        method_text = "高斯模糊" if self.blur_method == "simple" else "像素化"
        vc_text = "运行中" if self.virtual_camera and self.virtual_camera.running else "未启动"
        self.info_label.setText(f"人脸数量: {len(faces)} | 处理方法: {method_text} | 虚拟摄像头: {vc_text}")
        for (startX, startY, endX, endY) in faces:
            face_roi = result[startY:endY, startX:endX]
            if face_roi.size == 0:
                continue
            if self.blur_method == "simple":
                blurred = anonymize_face_simple(face_roi, self.blur_factor)
            else:
                blurred = anonymize_face_pixelate(face_roi, self.pixel_blocks)
            result[startY:endY, startX:endX] = blurred
        return result
    
    def _update_preview(self, frame):
        display_width = 960
        display_height = 540
        if frame.shape[1] != display_width or frame.shape[0] != display_height:
            frame = cv2.resize(frame, (display_width, display_height))
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        self.preview_label.setPixmap(pixmap)
    
    def _on_camera_error(self, error_msg):
        QMessageBox.critical(self, "错误", error_msg)
        self._stop_camera()
    
    def _on_blur_enabled_changed(self, state):
        self.enable_blur = (state == Qt.CheckState.Checked.value)
    
    def _on_method_changed(self, index):
        self.blur_method = "simple" if index == 0 else "pixelated"
    
    def _on_strength_changed(self, value):
        if self.blur_method == "simple":
            self.blur_factor = value / 10.0
            self.strength_label.setText(f"{self.blur_factor:.1f}")
        else:
            self.pixel_blocks = max(5, min(50, int(60 - value / 2)))
            self.strength_label.setText(f"{self.pixel_blocks}")
    
    def _on_confidence_changed(self, value):
        self.confidence_threshold = value / 100.0
        self.conf_label.setText(f"{self.confidence_threshold:.2f}")
        if self.face_detector:
            self.face_detector.confidence_threshold = self.confidence_threshold
    
    def _toggle_virtual_camera(self):
        if self.virtual_camera is None or not self.virtual_camera.running:
            self._start_virtual_camera()
        else:
            self._stop_virtual_camera()
    
    def _start_virtual_camera(self):
        if self.current_frame is None:
            QMessageBox.warning(self, "警告", "请先启动摄像头")
            return
        res_text = self.res_combo.currentText()
        width, height = map(int, res_text.split("x"))
        self.virtual_camera = VirtualCameraWorker(width, height)
        self.virtual_camera.status_update.connect(self._on_vc_status_update)
        self.virtual_camera.start()
        self.vc_btn.setText("🛑 停止虚拟摄像头")
        self.vc_btn.setStyleSheet("background-color: #6c757d; color: white;")
    
    def _stop_virtual_camera(self):
        if self.virtual_camera:
            self.virtual_camera.stop()
            self.virtual_camera = None
        self.vc_btn.setText("🔴 启动虚拟摄像头")
        self.vc_btn.setStyleSheet("background-color: #dc3545; color: white;")
        self.vc_status.setText("状态: 未启动")
        self.vc_status.setStyleSheet("color: gray;")
    
    def _on_vc_status_update(self, message):
        if "错误" in message:
            self.vc_status.setText(f"状态: {message}")
            self.vc_status.setStyleSheet("color: red;")
        else:
            self.vc_status.setText(f"状态: {message}")
            self.vc_status.setStyleSheet("color: green;")
    
    def _update_fps(self):
        self.last_fps = self.frame_count
        self.frame_count = 0
        self.fps_label.setText(f"FPS: {self.last_fps}")
    
    # ===== 图片处理功能 =====
    def _select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff)"
        )
        if file_path:
            self.current_image_path = file_path
            self.image_path_label.setText(file_path)
            self.current_image = cv2.imread(file_path)
            if self.current_image is not None:
                self._display_image(self.current_image, self.original_image_label, "原图")
                self.image_info_label.setText(f"图片尺寸: {self.current_image.shape[1]}x{self.current_image.shape[0]}")
    
    def _process_image(self):
        if self.current_image is None:
            QMessageBox.warning(self, "警告", "请先选择图片")
            return
        method = "simple" if self.image_method_combo.currentIndex() == 0 else "pixelated"
        factor = self.image_strength_slider.value() / 10.0
        blocks = max(5, min(50, int(60 - self.image_strength_slider.value() / 2)))
        self.processed_image = self.image_processor.process_array(
            self.current_image, method, factor, blocks
        )
        self._display_image(self.processed_image, self.result_image_label, "处理结果")
        face_count = len(self.face_detector.detect(self.current_image))
        self.image_info_label.setText(f"检测到 {face_count} 个人脸 | 处理完成")
    
    def _save_image(self):
        if self.processed_image is None:
            QMessageBox.warning(self, "警告", "请先处理图片")
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存图片", "blurred_image.png",
            "PNG (*.png);;JPEG (*.jpg);;BMP (*.bmp)"
        )
        if file_path:
            cv2.imwrite(file_path, self.processed_image)
            QMessageBox.information(self, "成功", f"图片已保存到:\n{file_path}")
    
    def _display_image(self, image, label, title):
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w = rgb_image.shape[:2]
        max_size = 400
        if w > max_size or h > max_size:
            scale = max_size / max(w, h)
            new_w, new_h = int(w * scale), int(h * scale)
            rgb_image = cv2.resize(rgb_image, (new_w, new_h))
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        label.setPixmap(pixmap)
    
    # ===== 视频处理功能 =====
    def _select_video(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择视频", "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv)"
        )
        if file_path:
            self.current_video_path = file_path
            self.video_path_label.setText(file_path)
            self.video_info_label.setText(f"已选择: {os.path.basename(file_path)}")
    
    def _process_video(self):
        if self.current_video_path is None:
            QMessageBox.warning(self, "警告", "请先选择视频")
            return
        output_path, _ = QFileDialog.getSaveFileName(
            self, "保存视频", "blurred_video.mp4",
            "MP4 (*.mp4);;AVI (*.avi)"
        )
        if not output_path:
            return
        method = "simple" if self.video_method_combo.currentIndex() == 0 else "pixelated"
        factor = self.video_strength_slider.value() / 10.0
        blocks = max(5, min(50, int(60 - self.video_strength_slider.value() / 2)))
        self.video_processor = VideoProcessorThread(
            self.current_video_path, output_path, self.face_detector, method, factor, blocks
        )
        self.video_processor.progress_update.connect(self.video_progress.setValue)
        self.video_processor.frame_processed.connect(lambda f: self._display_image(f, self.video_preview_label, "预览"))
        self.video_processor.finished_signal.connect(self._on_video_finished)
        self.video_processor.start()
        self.video_process_btn.setEnabled(False)
        self.video_stop_btn.setEnabled(True)
    
    def _stop_video(self):
        if self.video_processor:
            self.video_processor.stop()
    
    def _on_video_finished(self, success, message):
        self.video_process_btn.setEnabled(True)
        self.video_stop_btn.setEnabled(False)
        if success:
            QMessageBox.information(self, "完成", message)
        else:
            QMessageBox.warning(self, "处理结果", message)
    
    # ===== 批量处理功能 =====
    def _add_batch_files(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择文件", "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff)"
        )
        for path in file_paths:
            if path not in self.batch_files:
                self.batch_files.append(path)
                self.file_list_widget.addItem(os.path.basename(path))
    
    def _select_output_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if dir_path:
            self.output_dir = dir_path
            self.output_dir_label.setText(dir_path)
    
    def _process_batch(self):
        if not self.batch_files:
            QMessageBox.warning(self, "警告", "请先添加文件")
            return
        if not self.output_dir:
            QMessageBox.warning(self, "警告", "请选择输出目录")
            return
        method = "simple" if self.batch_method_combo.currentIndex() == 0 else "pixelated"
        self.batch_result_table.setRowCount(0)
        self.batch_processor = BatchProcessorThread(
            self.batch_files, self.output_dir, self.face_detector, method
        )
        self.batch_processor.progress_update.connect(self._on_batch_progress)
        self.batch_processor.file_finished.connect(self._on_batch_file_finished)
        self.batch_processor.finished_signal.connect(self._on_batch_finished)
        self.batch_processor.start()
        self.batch_process_btn.setEnabled(False)
        self.batch_stop_btn.setEnabled(True)
    
    def _stop_batch(self):
        if self.batch_processor:
            self.batch_processor.stop()
    
    def _on_batch_progress(self, current, total, filename):
        self.batch_progress.setRange(0, total)
        self.batch_progress.setValue(current)
        self.status_bar.showMessage(f"正在处理: {filename} ({current}/{total})")
    
    def _on_batch_file_finished(self, filename, success, message):
        row = self.batch_result_table.rowCount()
        self.batch_result_table.insertRow(row)
        self.batch_result_table.setItem(row, 0, QTableWidgetItem(filename))
        self.batch_result_table.setItem(row, 1, QTableWidgetItem("成功" if success else "失败"))
        self.batch_result_table.setItem(row, 2, QTableWidgetItem(message))
    
    def _on_batch_finished(self, success, message):
        self.batch_process_btn.setEnabled(True)
        self.batch_stop_btn.setEnabled(False)
        self.status_bar.showMessage(message)
        QMessageBox.information(self, "完成", message)
    
    def closeEvent(self, event):
        self._stop_virtual_camera()
        self._stop_camera()
        if self.video_processor:
            self.video_processor.stop()
        if self.batch_processor:
            self.batch_processor.stop()
        event.accept()


def main():
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    app.setApplicationName("人脸模糊工具")
    app.setApplicationVersion("2.0.0")
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
