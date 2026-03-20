"""
虚拟摄像头 - 将人脸模糊处理后的视频流输出为虚拟摄像头
支持接入B站直播、微信、钉钉、腾讯会议等软件

使用方法:
1. 安装依赖: pip install pyvirtualcam opencv-python numpy
2. 安装虚拟摄像头驱动 (Windows推荐 OBS Virtual Camera 或 UnityCapture)
3. 运行: python virtual_camera.py
4. 在直播/聊天软件中选择虚拟摄像头设备
"""

import cv2
import numpy as np
import argparse
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'opencv-face-blurring'))

from pyimagesearch.face_blurring import anonymize_face_simple, anonymize_face_pixelate


def load_face_detector(face_dir="opencv-face-blurring/face_detector"):
    """加载人脸检测模型"""
    prototxt_path = os.path.join(face_dir, "deploy.prototxt")
    weights_path = os.path.join(face_dir, "res10_300x300_ssd_iter_140000.caffemodel")
    
    if not os.path.exists(prototxt_path) or not os.path.exists(weights_path):
        print(f"[错误] 找不到模型文件，请确保路径正确: {face_dir}")
        print("[提示] 可以从以下地址下载模型:")
        print("       https://github.com/opencv/opencv_3rdparty/raw/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel")
        sys.exit(1)
    
    net = cv2.dnn.readNet(prototxt_path, weights_path)
    return net


def detect_faces(frame, net, confidence_threshold=0.5):
    """检测人脸并返回坐标列表"""
    (h, w) = frame.shape[:2]
    blob = cv2.dnn.blobFromImage(frame, 1.0, (300, 300), (104.0, 177.0, 123.0))
    net.setInput(blob)
    detections = net.forward()
    
    faces = []
    for i in range(0, detections.shape[2]):
        confidence = detections[0, 0, i, 2]
        if confidence > confidence_threshold:
            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            (startX, startY, endX, endY) = box.astype("int")
            # 确保坐标在有效范围内
            startX, startY = max(0, startX), max(0, startY)
            endX, endY = min(w, endX), min(h, endY)
            faces.append((startX, startY, endX, endY))
    
    return faces


def process_frame(frame, faces, method="simple", factor=3.0, blocks=20):
    """处理帧，模糊人脸"""
    for (startX, startY, endX, endY) in faces:
        face_roi = frame[startY:endY, startX:endX]
        if face_roi.size == 0:
            continue
            
        if method == "simple":
            blurred_face = anonymize_face_simple(face_roi, factor=factor)
        else:
            blurred_face = anonymize_face_pixelate(face_roi, blocks=blocks)
        
        frame[startY:endY, startX:endX] = blurred_face
    
    return frame


def list_virtual_cameras():
    """列出可用的虚拟摄像头后端"""
    try:
        import pyvirtualcam
        # 尝试获取可用的摄像头
        print("[信息] 可用的虚拟摄像头后端:")
        # pyvirtualcam 会自动检测可用的后端
        return True
    except ImportError:
        return False


def run_virtual_camera(args):
    """运行虚拟摄像头"""
    try:
        import pyvirtualcam
    except ImportError:
        print("[错误] 未安装 pyvirtualcam，请先安装: pip install pyvirtualcam")
        print("[提示] Windows用户还需要安装虚拟摄像头驱动，推荐:")
        print("       1. OBS Virtual Camera (安装OBS Studio后自带)")
        print("       2. UnityCapture (https://github.com/schellingb/UnityCapture)")
        sys.exit(1)
    
    # 加载人脸检测器
    print("[信息] 正在加载人脸检测模型...")
    net = load_face_detector(args.face)
    
    # 打开摄像头
    print(f"[信息] 正在打开摄像头 (设备ID: {args.device})...")
    cap = cv2.VideoCapture(args.device)
    if not cap.isOpened():
        print(f"[错误] 无法打开摄像头设备 {args.device}")
        sys.exit(1)
    
    # 设置分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    cap.set(cv2.CAP_PROP_FPS, args.fps)
    
    # 获取实际分辨率
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[信息] 摄像头分辨率: {actual_width}x{actual_height}")
    
    # 启动虚拟摄像头
    print(f"[信息] 正在启动虚拟摄像头 ({args.width}x{args.height}@{args.fps}fps)...")
    print(f"[信息] 模糊方法: {args.method}")
    
    try:
        with pyvirtualcam.Camera(width=args.width, height=args.height, fps=args.fps) as cam:
            print(f"[成功] 虚拟摄像头已启动: {cam.device}")
            print("[提示] 请在直播/聊天软件中选择上述虚拟摄像头设备")
            print("[提示] 按 Ctrl+C 停止")
            
            frame_time = 1.0 / args.fps
            import time
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("[警告] 无法读取摄像头帧")
                    continue
                
                # 调整分辨率
                if frame.shape[1] != args.width or frame.shape[0] != args.height:
                    frame = cv2.resize(frame, (args.width, args.height))
                
                # 检测人脸
                faces = detect_faces(frame, net, args.confidence)
                
                # 处理帧（模糊人脸）
                processed_frame = process_frame(
                    frame.copy(), faces, 
                    method=args.method, 
                    factor=args.factor, 
                    blocks=args.blocks
                )
                
                # 转换颜色格式 (BGR -> RGB)
                rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
                
                # 发送到虚拟摄像头
                cam.send(rgb_frame)
                cam.sleep_until_next_frame()
                
    except KeyboardInterrupt:
        print("\n[信息] 正在停止...")
    except Exception as e:
        print(f"[错误] {e}")
        import traceback
        traceback.print_exc()
    finally:
        cap.release()
        print("[信息] 已停止")


def main():
    parser = argparse.ArgumentParser(
        description="虚拟摄像头 - 实时人脸模糊",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基本使用
  python virtual_camera.py
  
  # 使用像素化模糊
  python virtual_camera.py --method pixelated --blocks 15
  
  # 指定摄像头设备和分辨率
  python virtual_camera.py --device 1 --width 1280 --height 720
  
  # 调整模糊强度
  python virtual_camera.py --factor 5.0
        """
    )
    
    parser.add_argument("-f", "--face", type=str, 
                        default="opencv-face-blurring/face_detector",
                        help="人脸检测模型目录路径 (默认: opencv-face-blurring/face_detector)")
    parser.add_argument("-d", "--device", type=int, default=0,
                        help="摄像头设备ID (默认: 0)")
    parser.add_argument("-m", "--method", type=str, default="simple",
                        choices=["simple", "pixelated"],
                        help="模糊方法: simple=高斯模糊, pixelated=像素化 (默认: simple)")
    parser.add_argument("--factor", type=float, default=3.0,
                        help="高斯模糊强度，越大越模糊 (默认: 3.0)")
    parser.add_argument("--blocks", type=int, default=20,
                        help="像素化块数，越小越模糊 (默认: 20)")
    parser.add_argument("-c", "--confidence", type=float, default=0.5,
                        help="人脸检测置信度阈值 (默认: 0.5)")
    parser.add_argument("--width", type=int, default=1280,
                        help="输出宽度 (默认: 1280)")
    parser.add_argument("--height", type=int, default=720,
                        help="输出高度 (默认: 720)")
    parser.add_argument("--fps", type=int, default=30,
                        help="输出帧率 (默认: 30)")
    
    args = parser.parse_args()
    
    # 检查依赖
    try:
        import pyvirtualcam
        import cv2
        import numpy
    except ImportError as e:
        print(f"[错误] 缺少依赖: {e}")
        print("[提示] 请运行: pip install pyvirtualcam opencv-python numpy")
        sys.exit(1)
    
    run_virtual_camera(args)


if __name__ == "__main__":
    main()
