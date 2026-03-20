"""
打包脚本 - 将应用程序打包为exe文件
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def clean_build():
    """清理构建目录"""
    dirs_to_remove = ['build', 'dist', '__pycache__', '*.spec']
    for pattern in dirs_to_remove:
        for path in Path('.').glob(pattern):
            if path.is_dir():
                shutil.rmtree(path)
                print(f"已删除目录: {path}")
            elif path.is_file():
                path.unlink()
                print(f"已删除文件: {path}")


def copy_models():
    """复制人脸检测模型到输出目录"""
    model_source = Path('../opencv-face-blurring/face_detector')
    model_dest = Path('dist/FaceBlurApp/face_detector')
    
    if model_source.exists():
        model_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(model_source, model_dest, dirs_exist_ok=True)
        print(f"已复制模型文件到: {model_dest}")
    else:
        print("警告: 找不到模型文件，请手动复制face_detector目录到输出目录")


def build_exe():
    """构建exe文件"""
    print("=" * 60)
    print("开始打包人脸模糊虚拟摄像头应用程序")
    print("=" * 60)
    
    # 清理旧构建
    print("\n[1/4] 清理旧构建文件...")
    clean_build()
    
    # PyInstaller命令
    print("\n[2/4] 运行PyInstaller打包...")
    cmd = [
        'pyinstaller',
        '--name=FaceBlurApp',
        '--windowed',
        '--onefile',
        '--icon=NONE',
        '--add-data', f'../opencv-face-blurring/face_detector;face_detector',
        '--hidden-import=cv2',
        '--hidden-import=numpy',
        '--hidden-import=PyQt6',
        '--hidden-import=PyQt6.QtCore',
        '--hidden-import=PyQt6.QtGui',
        '--hidden-import=PyQt6.QtWidgets',
        '--collect-all', 'cv2',
        '--collect-all', 'numpy',
        '--collect-all', 'PyQt6',
        '--noconfirm',
        'main_app.py'
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"打包失败: {e}")
        print(e.stdout)
        print(e.stderr)
        return False
    
    # 复制额外文件
    print("\n[3/4] 复制资源文件...")
    copy_models()
    
    # 创建启动脚本
    print("\n[4/4] 创建启动脚本...")
    create_launcher()
    
    print("\n" + "=" * 60)
    print("打包完成!")
    print(f"输出目录: {Path('dist/FaceBlurApp').absolute()}")
    print("=" * 60)
    return True


def create_launcher():
    """创建启动脚本"""
    launcher_content = '''@echo off
chcp 65001 >nul
echo ========================================
echo 人脸模糊虚拟摄像头
echo Face Blur Virtual Camera
echo ========================================
echo.
echo 正在启动应用程序...
echo.
start "" "%~dp0FaceBlurApp.exe"
'''
    
    launcher_path = Path('dist/FaceBlurApp/启动人脸模糊虚拟摄像头.bat')
    launcher_path.write_text(launcher_content, encoding='utf-8')
    print(f"已创建启动脚本: {launcher_path}")
    
    # 创建README
    readme_content = '''# 人脸模糊虚拟摄像头

## 使用说明

### 方法一：直接运行
双击 `FaceBlurApp.exe` 启动应用程序

### 方法二：使用启动脚本
双击 `启动人脸模糊虚拟摄像头.bat`

## 功能说明

1. **启动摄像头** - 选择摄像头设备并启动预览
2. **人脸模糊** - 自动检测并模糊人脸
   - 支持高斯模糊和像素化两种方法
   - 可调整模糊强度和检测阈值
3. **虚拟摄像头** - 输出到虚拟摄像头设备
   - 支持微信视频聊天
   - 支持钉钉视频会议/直播
   - 支持腾讯会议
   - 支持OBS Studio
   - 支持其他视频软件

## 系统要求

- Windows 10/11
- 摄像头设备
- 虚拟摄像头驱动（可选，推荐OBS Virtual Camera）

## 注意事项

1. 首次运行可能需要安装虚拟摄像头驱动
2. 推荐使用OBS Virtual Camera获得最佳兼容性
3. 如遇杀毒软件拦截，请添加信任

## 技术支持

如有问题，请联系开发者
'''
    
    readme_path = Path('dist/FaceBlurApp/README.txt')
    readme_path.write_text(readme_content, encoding='utf-8')
    print(f"已创建说明文档: {readme_path}")


if __name__ == "__main__":
    build_exe()
