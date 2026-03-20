"""
人脸模糊虚拟摄像头 - 主应用程序
集成直播、微信、钉钉、腾讯会议等软件支持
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
    QSystemTrayIcon, QMenu, QStyle
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject, QThread
from PyQt6.QtGui import QImage, QPixmap, QIcon, QAction, QFont

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'opencv-face-blurring'))

try:
    from pyimagesearch.face_blurring import anonymize_face_simple, anonymize_face_pixelate
except ImportError:
    # 备用导入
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
            
        # 设置分辨率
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
        """加载人脸检测模型"""
        # 尝试多个路径
        possible_paths = [
            self.model_dir,
            os.path.join(os.path.dirname(__file__), '..', 'opencv-face-blurring', 'face_detector'),
            os.path.join(os.path.dirname(__file__), 'face_detector'),
            'face_detector',
        ]
        
        for path in possible_paths:
            prototxt = os.path.join(path, "deploy.prototxt")
            weights = os.path.join(path, "res10_300x300_ssd_iter_140000.caffemodel")
            
            if os.path.exists(prototxt) and os.path.exists(weights):
                self.net = cv2.dnn.readNet(prototxt, weights)
                return
        
        raise FileNotFoundError("找不到人脸检测模型文件")
    
    def detect(self, frame):
        """检测人脸"""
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


class VirtualCameraWorker(QThread):
    """虚拟摄像头工作线程"""
    status_update = pyqtSignal(str)
    
    def __init__(self, width=1280, height=720, fps=30):
        super().__init__()
        self.width = width
        self.height = height
        self.fps = fps
        self.running = False
        self.current_frame = None
        self.frame_lock = threading.Lock()
        
    def update_frame(self, frame):
        """更新当前帧"""
        with self.frame_lock:
            self.current_frame = frame.copy() if frame is not None else None
    
    def run(self):
        try:
            import pyvirtualcam
        except ImportError:
            self.status_update.emit("错误：未安装pyvirtualcam")
            return
        
        try:
            with pyvirtualcam.Camera(width=self.width, height=self.height, fps=self.fps) as cam:
                self.status_update.emit(f"虚拟摄像头已启动: {cam.device}")
                self.running = True
                
                while self.running:
                    with self.frame_lock:
                        if self.current_frame is not None:
                            # 转换BGR到RGB
                            rgb_frame = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)
                            # 确保尺寸正确
                            if rgb_frame.shape[:2] != (self.height, self.width):
                                rgb_frame = cv2.resize(rgb_frame, (self.width, self.height))
                            cam.send(rgb_frame)
                    cam.sleep_until_next_frame()
                    
        except Exception as e:
            self.status_update.emit(f"虚拟摄像头错误: {str(e)}")
    
    def stop(self):
        self.running = False
        self.wait(2000)


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("人脸模糊虚拟摄像头 - Face Blur Virtual Camera")
        self.setMinimumSize(1400, 900)
        
        # 初始化组件
        self.camera_thread = None
        self.face_detector = None
        self.virtual_camera = None
        self.current_frame = None
        self.processed_frame = None
        
        # 设置参数
        self.blur_method = "simple"  # simple 或 pixelated
        self.blur_factor = 3.0
        self.pixel_blocks = 20
        self.confidence_threshold = 0.5
        self.enable_blur = True
        self.show_preview = True
        
        self._init_ui()
        self._init_detector()
        self._setup_timer()
        
    def _init_ui(self):
        """初始化界面"""
        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # 分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧控制面板
        left_panel = self._create_control_panel()
        splitter.addWidget(left_panel)
        
        # 右侧预览区域
        right_panel = self._create_preview_panel()
        splitter.addWidget(right_panel)
        
        splitter.setSizes([350, 1050])
        layout.addWidget(splitter)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 - 请点击'启动摄像头'")
        
        # FPS计数器
        self.fps_label = QLabel("FPS: 0")
        self.status_bar.addPermanentWidget(self.fps_label)
        
    def _create_control_panel(self):
        """创建控制面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # ===== 摄像头设置 =====
        cam_group = QGroupBox("📷 摄像头设置")
        cam_layout = QVBoxLayout(cam_group)
        
        # 设备选择
        device_layout = QHBoxLayout()
        device_layout.addWidget(QLabel("设备:"))
        self.device_combo = QComboBox()
        self._enumerate_cameras()
        device_layout.addWidget(self.device_combo)
        cam_layout.addLayout(device_layout)
        
        # 分辨率
        res_layout = QHBoxLayout()
        res_layout.addWidget(QLabel("分辨率:"))
        self.res_combo = QComboBox()
        self.res_combo.addItems(["640x480", "1280x720", "1920x1080"])
        self.res_combo.setCurrentIndex(1)
        res_layout.addWidget(self.res_combo)
        cam_layout.addLayout(res_layout)
        
        # 启动/停止按钮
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
        
        layout.addWidget(cam_group)
        
        # ===== 模糊设置 =====
        blur_group = QGroupBox("🔒 模糊设置")
        blur_layout = QVBoxLayout(blur_group)
        
        # 启用模糊
        self.enable_blur_cb = QCheckBox("启用人脸模糊")
        self.enable_blur_cb.setChecked(True)
        self.enable_blur_cb.stateChanged.connect(self._on_blur_enabled_changed)
        blur_layout.addWidget(self.enable_blur_cb)
        
        # 模糊方法
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("方法:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["高斯模糊", "像素化"])
        self.method_combo.currentIndexChanged.connect(self._on_method_changed)
        method_layout.addWidget(self.method_combo)
        blur_layout.addLayout(method_layout)
        
        # 模糊强度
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
        
        # 检测置信度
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
        
        layout.addWidget(blur_group)
        
        # ===== 虚拟摄像头 =====
        vc_group = QGroupBox("📡 虚拟摄像头")
        vc_layout = QVBoxLayout(vc_group)
        
        self.vc_status = QLabel("状态: 未启动")
        self.vc_status.setStyleSheet("color: gray;")
        vc_layout.addWidget(self.vc_status)
        
        self.vc_btn = QPushButton("🔴 启动虚拟摄像头")
        self.vc_btn.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold;")
        self.vc_btn.clicked.connect(self._toggle_virtual_camera)
        vc_layout.addWidget(self.vc_btn)
        
        # 使用说明
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setMaximumHeight(120)
        help_text.setText(
            "使用说明:\n"
            "1. 启动摄像头\n"
            "2. 调整模糊设置\n"
            "3. 启动虚拟摄像头\n"
            "4. 在微信/钉钉/腾讯会议中选择虚拟摄像头设备"
        )
        vc_layout.addWidget(help_text)
        
        layout.addWidget(vc_group)
        
        # ===== 软件支持 =====
        support_group = QGroupBox("💬 支持的软件")
        support_layout = QVBoxLayout(support_group)
        
        support_text = QLabel(
            "✅ 微信视频聊天\n"
            "✅ 钉钉视频会议\n"
            "✅ 腾讯会议\n"
            "✅ 钉钉直播\n"
            "✅ B站直播\n"
            "✅ OBS Studio\n"
            "✅ 其他支持摄像头的软件"
        )
        support_layout.addWidget(support_text)
        
        layout.addWidget(support_group)
        
        # 添加弹性空间
        layout.addStretch()
        
        return panel
    
    def _create_preview_panel(self):
        """创建预览面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 标题
        title = QLabel("🎥 实时预览")
        title.setFont(QFont("微软雅黑", 12, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # 预览标签
        self.preview_label = QLabel()
        self.preview_label.setMinimumSize(1280, 720)
        self.preview_label.setStyleSheet("background-color: #1a1a1a; border: 2px solid #333;")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setText("请点击'启动摄像头'开始预览")
        layout.addWidget(self.preview_label)
        
        # 信息显示
        self.info_label = QLabel("人脸数量: 0 | 处理方法: 高斯模糊 | 虚拟摄像头: 未启动")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)
        
        return panel
    
    def _enumerate_cameras(self):
        """枚举可用摄像头"""
        self.device_combo.clear()
        for i in range(10):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                self.device_combo.addItem(f"摄像头 {i}", i)
                cap.release()
        if self.device_combo.count() == 0:
            self.device_combo.addItem("未检测到摄像头", -1)
    
    def _init_detector(self):
        """初始化人脸检测器"""
        try:
            self.face_detector = FaceDetector()
            self.status_bar.showMessage("人脸检测模型加载成功")
        except Exception as e:
            self.status_bar.showMessage(f"模型加载失败: {str(e)}")
            QMessageBox.warning(self, "警告", f"人脸检测模型加载失败:\n{str(e)}\n\n请确保模型文件存在。")
    
    def _setup_timer(self):
        """设置定时器"""
        self.fps_timer = QTimer()
        self.fps_timer.timeout.connect(self._update_fps)
        self.fps_timer.start(1000)
        
        self.frame_count = 0
        self.last_fps = 0
    
    def _toggle_camera(self):
        """启动/停止摄像头"""
        if self.camera_thread is None or not self.camera_thread.isRunning():
            self._start_camera()
        else:
            self._stop_camera()
    
    def _start_camera(self):
        """启动摄像头"""
        device_id = self.device_combo.currentData()
        if device_id == -1:
            QMessageBox.warning(self, "警告", "未检测到可用的摄像头设备")
            return
        
        # 解析分辨率
        res_text = self.res_combo.currentText()
        width, height = map(int, res_text.split("x"))
        
        # 创建并启动摄像头线程
        self.camera_thread = CameraThread(device_id, width, height)
        self.camera_thread.frame_ready.connect(self._on_frame_ready)
        self.camera_thread.error_occurred.connect(self._on_camera_error)
        self.camera_thread.start()
        
        self.start_btn.setText("⏸ 暂停")
        self.start_btn.setStyleSheet("background-color: #ffc107; color: black; font-weight: bold;")
        self.stop_btn.setEnabled(True)
        self.status_bar.showMessage("摄像头已启动")
    
    def _stop_camera(self):
        """停止摄像头"""
        if self.camera_thread:
            self.camera_thread.stop()
            self.camera_thread = None
        
        self.start_btn.setText("▶ 启动摄像头")
        self.start_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold;")
        self.stop_btn.setEnabled(False)
        self.preview_label.setText("请点击'启动摄像头'开始预览")
        self.status_bar.showMessage("摄像头已停止")
    
    def _on_frame_ready(self, frame):
        """帧就绪处理"""
        self.current_frame = frame
        self.frame_count += 1
        
        # 处理帧
        if self.enable_blur and self.face_detector:
            processed = self._process_frame(frame)
        else:
            processed = frame.copy()
        
        self.processed_frame = processed
        
        # 更新虚拟摄像头
        if self.virtual_camera and self.virtual_camera.running:
            self.virtual_camera.update_frame(processed)
        
        # 更新预览
        if self.show_preview:
            self._update_preview(processed)
    
    def _process_frame(self, frame):
        """处理帧（人脸检测和模糊）"""
        result = frame.copy()
        
        if self.face_detector is None:
            return result
        
        # 检测人脸
        faces = self.face_detector.detect(frame)
        
        # 更新信息
        method_text = "高斯模糊" if self.blur_method == "simple" else "像素化"
        vc_text = "运行中" if self.virtual_camera and self.virtual_camera.running else "未启动"
        self.info_label.setText(f"人脸数量: {len(faces)} | 处理方法: {method_text} | 虚拟摄像头: {vc_text}")
        
        # 模糊人脸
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
        """更新预览显示"""
        # 调整大小以适应显示区域
        display_width = 1280
        display_height = 720
        
        if frame.shape[1] != display_width or frame.shape[0] != display_height:
            frame = cv2.resize(frame, (display_width, display_height))
        
        # 转换格式
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        self.preview_label.setPixmap(pixmap)
    
    def _on_camera_error(self, error_msg):
        """摄像头错误处理"""
        QMessageBox.critical(self, "错误", error_msg)
        self._stop_camera()
    
    def _on_blur_enabled_changed(self, state):
        """模糊启用状态改变"""
        self.enable_blur = (state == Qt.CheckState.Checked.value)
    
    def _on_method_changed(self, index):
        """模糊方法改变"""
        self.blur_method = "simple" if index == 0 else "pixelated"
        if self.blur_method == "simple":
            self.strength_label.setText(f"{self.blur_factor:.1f}")
        else:
            self.strength_label.setText(f"{self.pixel_blocks}")
    
    def _on_strength_changed(self, value):
        """模糊强度改变"""
        if self.blur_method == "simple":
            self.blur_factor = value / 10.0
            self.strength_label.setText(f"{self.blur_factor:.1f}")
        else:
            self.pixel_blocks = max(5, min(50, int(60 - value / 2)))
            self.strength_label.setText(f"{self.pixel_blocks}")
    
    def _on_confidence_changed(self, value):
        """置信度改变"""
        self.confidence_threshold = value / 100.0
        self.conf_label.setText(f"{self.confidence_threshold:.2f}")
        if self.face_detector:
            self.face_detector.confidence_threshold = self.confidence_threshold
    
    def _toggle_virtual_camera(self):
        """启动/停止虚拟摄像头"""
        if self.virtual_camera is None or not self.virtual_camera.running:
            self._start_virtual_camera()
        else:
            self._stop_virtual_camera()
    
    def _start_virtual_camera(self):
        """启动虚拟摄像头"""
        try:
            import pyvirtualcam
        except ImportError:
            QMessageBox.critical(
                self, "错误",
                "未安装pyvirtualcam库\n\n"
                "请运行以下命令安装:\n"
                "pip install pyvirtualcam\n\n"
                "Windows用户还需要安装虚拟摄像头驱动，推荐:\n"
                "1. OBS Virtual Camera (安装OBS Studio后自带)\n"
                "2. UnityCapture"
            )
            return
        
        # 检查是否有帧
        if self.current_frame is None:
            QMessageBox.warning(self, "警告", "请先启动摄像头")
            return
        
        # 解析分辨率
        res_text = self.res_combo.currentText()
        width, height = map(int, res_text.split("x"))
        
        # 创建虚拟摄像头线程
        self.virtual_camera = VirtualCameraWorker(width, height)
        self.virtual_camera.status_update.connect(self._on_vc_status_update)
        self.virtual_camera.start()
        
        self.vc_btn.setText("🛑 停止虚拟摄像头")
        self.vc_btn.setStyleSheet("background-color: #6c757d; color: white; font-weight: bold;")
    
    def _stop_virtual_camera(self):
        """停止虚拟摄像头"""
        if self.virtual_camera:
            self.virtual_camera.stop()
            self.virtual_camera = None
        
        self.vc_btn.setText("🔴 启动虚拟摄像头")
        self.vc_btn.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold;")
        self.vc_status.setText("状态: 未启动")
        self.vc_status.setStyleSheet("color: gray;")
    
    def _on_vc_status_update(self, message):
        """虚拟摄像头状态更新"""
        if "错误" in message:
            self.vc_status.setText(f"状态: {message}")
            self.vc_status.setStyleSheet("color: red;")
            QMessageBox.critical(self, "虚拟摄像头错误", message)
            self._stop_virtual_camera()
        else:
            self.vc_status.setText(f"状态: {message}")
            self.vc_status.setStyleSheet("color: green;")
    
    def _update_fps(self):
        """更新FPS显示"""
        self.last_fps = self.frame_count
        self.frame_count = 0
        self.fps_label.setText(f"FPS: {self.last_fps}")
    
    def closeEvent(self, event):
        """关闭事件"""
        self._stop_virtual_camera()
        self._stop_camera()
        event.accept()


def main():
    """主函数"""
    # 启用高DPI支持
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    app.setApplicationName("人脸模糊虚拟摄像头")
    app.setApplicationVersion("1.0.0")
    
    # 设置应用程序样式
    app.setStyle('Fusion')
    
    # 创建并显示主窗口
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
