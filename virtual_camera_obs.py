"""
OBS虚拟摄像头方案 - 适用于Windows系统
通过OBS的虚拟摄像头功能输出处理后的视频

优点:
- 稳定性好
- 兼容性强（支持微信、钉钉、腾讯会议、B站直播等）
- OBS自带，无需额外安装驱动

使用方法:
1. 安装OBS Studio (https://obsproject.com/)
2. 在OBS中: 工具 -> 虚拟摄像头 -> 启动
3. 运行此脚本
4. 在OBS中添加"窗口捕获"或"显示器捕获"，选择此脚本的预览窗口
5. 在微信/钉钉/B站等软件中选择 "OBS Virtual Camera"

或者使用自动模式 (需要安装 obs-websocket):
1. 安装 obs-websocket 插件
2. 运行: python virtual_camera_obs.py --auto
"""

import cv2
import numpy as np
import argparse
import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
import threading

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'opencv-face-blurring'))

from pyimagesearch.face_blurring import anonymize_face_simple, anonymize_face_pixelate


class VirtualCameraApp:
    """虚拟摄像头应用程序"""
    
    def __init__(self, args):
        self.args = args
        self.running = False
        self.cap = None
        self.net = None
        self.window_name = "虚拟摄像头 - 人脸模糊 (拖动此窗口到OBS中捕获)"
        
        # 加载模型
        self._load_model()
        
    def _load_model(self):
        """加载人脸检测模型"""
        prototxt_path = os.path.join(self.args.face, "deploy.prototxt")
        weights_path = os.path.join(self.args.face, "res10_300x300_ssd_iter_140000.caffemodel")
        
        if not os.path.exists(prototxt_path) or not os.path.exists(weights_path):
            raise FileNotFoundError(f"找不到模型文件，请确保路径正确: {self.args.face}")
        
        self.net = cv2.dnn.readNet(prototxt_path, weights_path)
        print("[信息] 人脸检测模型加载成功")
    
    def detect_faces(self, frame):
        """检测人脸"""
        (h, w) = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(frame, 1.0, (300, 300), (104.0, 177.0, 123.0))
        self.net.setInput(blob)
        detections = self.net.forward()
        
        faces = []
        for i in range(0, detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > self.args.confidence:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (startX, startY, endX, endY) = box.astype("int")
                startX, startY = max(0, startX), max(0, startY)
                endX, endY = min(w, endX), min(h, endY)
                faces.append((startX, startY, endX, endY))
        
        return faces
    
    def process_frame(self, frame, faces):
        """处理帧"""
        for (startX, startY, endX, endY) in faces:
            face_roi = frame[startY:endY, startX:endX]
            if face_roi.size == 0:
                continue
            
            if self.args.method == "simple":
                blurred_face = anonymize_face_simple(face_roi, factor=self.args.factor)
            else:
                blurred_face = anonymize_face_pixelate(face_roi, blocks=self.args.blocks)
            
            frame[startY:endY, startX:endX] = blurred_face
        
        return frame
    
    def run(self):
        """主循环"""
        # 打开摄像头
        self.cap = cv2.VideoCapture(self.args.device)
        if not self.cap.isOpened():
            print(f"[错误] 无法打开摄像头设备 {self.args.device}")
            return
        
        # 设置分辨率
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.args.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.args.height)
        
        # 创建窗口
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, self.args.width, self.args.height)
        
        print("=" * 60)
        print("虚拟摄像头已启动")
        print("=" * 60)
        print(f"窗口名称: {self.window_name}")
        print(f"分辨率: {self.args.width}x{self.args.height}")
        print(f"模糊方法: {self.args.method}")
        print("-" * 60)
        print("使用说明:")
        print("1. 在OBS中添加'窗口捕获'，选择此窗口")
        print("2. 在OBS中: 工具 -> 虚拟摄像头 -> 启动")
        print("3. 在微信/钉钉/B站等软件中选择 'OBS Virtual Camera'")
        print("-" * 60)
        print("快捷键:")
        print("  Q - 退出")
        print("  S - 切换模糊方法")
        print("  +/- - 调整模糊强度")
        print("  F - 切换全屏")
        print("=" * 60)
        
        self.running = True
        fps_counter = 0
        fps_time = cv2.getTickCount()
        current_fps = 0.0
        
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                continue
            
            # 调整分辨率
            if frame.shape[1] != self.args.width or frame.shape[0] != self.args.height:
                frame = cv2.resize(frame, (self.args.width, self.args.height))
            
            # 检测人脸
            faces = self.detect_faces(frame)
            
            # 处理帧
            processed = self.process_frame(frame.copy(), faces)
            
            # 计算FPS
            fps_counter += 1
            current_time = cv2.getTickCount()
            time_diff = (current_time - fps_time) / cv2.getTickFrequency()
            if time_diff >= 1.0:
                current_fps = fps_counter / time_diff
                fps_counter = 0
                fps_time = current_time
            
            # 显示信息
            info_text = f"FPS: {current_fps:.1f} | Faces: {len(faces)} | Method: {self.args.method}"
            cv2.putText(processed, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 显示提示
            hint_text = "Press Q to quit, S to switch method"
            cv2.putText(processed, hint_text, (10, self.args.height - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            
            # 显示画面
            cv2.imshow(self.window_name, processed)
            
            # 处理按键
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == ord('Q'):
                break
            elif key == ord('s') or key == ord('S'):
                # 切换模糊方法
                self.args.method = "pixelated" if self.args.method == "simple" else "simple"
                print(f"[信息] 切换到: {self.args.method}")
            elif key == ord('+') or key == ord('='):
                # 增加模糊强度
                if self.args.method == "simple":
                    self.args.factor = min(10.0, self.args.factor + 0.5)
                    print(f"[信息] 模糊强度: {self.args.factor}")
                else:
                    self.args.blocks = max(5, self.args.blocks - 2)
                    print(f"[信息] 像素块数: {self.args.blocks}")
            elif key == ord('-') or key == ord('_'):
                # 降低模糊强度
                if self.args.method == "simple":
                    self.args.factor = max(1.0, self.args.factor - 0.5)
                    print(f"[信息] 模糊强度: {self.args.factor}")
                else:
                    self.args.blocks = min(50, self.args.blocks + 2)
                    print(f"[信息] 像素块数: {self.args.blocks}")
            elif key == ord('f') or key == ord('F'):
                # 切换全屏
                is_fullscreen = cv2.getWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN)
                cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, 
                                     1 - is_fullscreen)
        
        self.stop()
    
    def stop(self):
        """停止"""
        self.running = False
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        print("[信息] 已停止")


class VirtualCameraGUI:
    """图形界面版本"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("虚拟摄像头 - 人脸模糊")
        self.root.geometry("400x500")
        self.root.resizable(False, False)
        
        self.app = None
        self.camera_thread = None
        
        self._create_ui()
    
    def _create_ui(self):
        """创建UI"""
        # 标题
        title = tk.Label(self.root, text="虚拟摄像头设置", font=("微软雅黑", 16, "bold"))
        title.pack(pady=10)
        
        # 设置区域
        frame = tk.LabelFrame(self.root, text="参数设置", padx=10, pady=10)
        frame.pack(fill="x", padx=15, pady=5)
        
        # 摄像头设备
        tk.Label(frame, text="摄像头设备:").grid(row=0, column=0, sticky="w", pady=5)
        self.device_var = tk.StringVar(value="0")
        tk.Entry(frame, textvariable=self.device_var, width=10).grid(row=0, column=1, sticky="w")
        
        # 分辨率
        tk.Label(frame, text="分辨率:").grid(row=1, column=0, sticky="w", pady=5)
        self.resolution_var = tk.StringVar(value="1280x720")
        resolutions = ["640x480", "1280x720", "1920x1080"]
        ttk.Combobox(frame, textvariable=self.resolution_var, values=resolutions, width=12).grid(row=1, column=1, sticky="w")
        
        # 模糊方法
        tk.Label(frame, text="模糊方法:").grid(row=2, column=0, sticky="w", pady=5)
        self.method_var = tk.StringVar(value="simple")
        methods = [("高斯模糊", "simple"), ("像素化", "pixelated")]
        method_frame = tk.Frame(frame)
        method_frame.grid(row=2, column=1, sticky="w")
        for text, value in methods:
            tk.Radiobutton(method_frame, text=text, variable=self.method_var, value=value).pack(side="left")
        
        # 模糊强度
        tk.Label(frame, text="模糊强度:").grid(row=3, column=0, sticky="w", pady=5)
        self.factor_var = tk.DoubleVar(value=3.0)
        tk.Scale(frame, from_=1.0, to=10.0, resolution=0.5, orient="horizontal", 
                variable=self.factor_var, length=150).grid(row=3, column=1, sticky="w")
        
        # 使用说明
        help_frame = tk.LabelFrame(self.root, text="使用说明", padx=10, pady=10)
        help_frame.pack(fill="both", expand=True, padx=15, pady=5)
        
        help_text = """
1. 确保已安装OBS Studio
2. 点击"启动虚拟摄像头"按钮
3. 在OBS中添加"窗口捕获"
4. 选择"虚拟摄像头 - 人脸模糊"窗口
5. 在OBS中: 工具 -> 虚拟摄像头 -> 启动
6. 在微信/B站等软件中选择"OBS Virtual Camera"

快捷键:
  Q - 退出
  S - 切换模糊方法
  +/- - 调整模糊强度
  F - 全屏
        """
        tk.Label(help_frame, text=help_text, justify="left", wraplength=350).pack()
        
        # 按钮
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)
        
        self.start_btn = tk.Button(btn_frame, text="▶ 启动虚拟摄像头", 
                                   command=self._start, bg="#28a745", fg="white",
                                   font=("微软雅黑", 12), width=15)
        self.start_btn.pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="退出", command=self._quit, 
                 font=("微软雅黑", 12), width=10).pack(side="left", padx=5)
    
    def _start(self):
        """启动"""
        try:
            # 解析参数
            device = int(self.device_var.get())
            width, height = map(int, self.resolution_var.get().split("x"))
            method = self.method_var.get()
            factor = self.factor_var.get()
            
            # 创建参数对象
            class Args:
                pass
            args = Args()
            args.device = device
            args.width = width
            args.height = height
            args.method = method
            args.factor = factor
            args.blocks = 20
            args.confidence = 0.5
            args.face = "opencv-face-blurring/face_detector"
            
            # 在新线程中运行
            self.camera_thread = threading.Thread(target=self._run_camera, args=(args,))
            self.camera_thread.daemon = True
            self.camera_thread.start()
            
            self.start_btn.config(state="disabled", text="运行中...")
            
        except Exception as e:
            messagebox.showerror("错误", str(e))
    
    def _run_camera(self, args):
        """运行摄像头"""
        try:
            self.app = VirtualCameraApp(args)
            self.app.run()
        except Exception as e:
            print(f"[错误] {e}")
        finally:
            self.root.after(0, self._on_camera_stop)
    
    def _on_camera_stop(self):
        """摄像头停止回调"""
        self.start_btn.config(state="normal", text="▶ 启动虚拟摄像头")
    
    def _quit(self):
        """退出"""
        if self.app:
            self.app.stop()
        self.root.quit()
    
    def run(self):
        """运行GUI"""
        self.root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="OBS虚拟摄像头 - 实时人脸模糊")
    parser.add_argument("-f", "--face", type=str, 
                        default="opencv-face-blurring/face_detector",
                        help="人脸检测模型目录")
    parser.add_argument("-d", "--device", type=int, default=0,
                        help="摄像头设备ID")
    parser.add_argument("-m", "--method", type=str, default="simple",
                        choices=["simple", "pixelated"],
                        help="模糊方法")
    parser.add_argument("--factor", type=float, default=3.0,
                        help="高斯模糊强度")
    parser.add_argument("--blocks", type=int, default=20,
                        help="像素化块数")
    parser.add_argument("-c", "--confidence", type=float, default=0.5,
                        help="检测置信度")
    parser.add_argument("--width", type=int, default=1280,
                        help="宽度")
    parser.add_argument("--height", type=int, default=720,
                        help="高度")
    parser.add_argument("--gui", action="store_true",
                        help="使用图形界面")
    
    args = parser.parse_args()
    
    if args.gui:
        app = VirtualCameraGUI()
        app.run()
    else:
        app = VirtualCameraApp(args)
        app.run()


if __name__ == "__main__":
    main()
