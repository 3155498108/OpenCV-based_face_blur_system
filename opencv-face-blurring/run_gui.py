#!/usr/bin/env python3
"""
Face Blur GUI - 启动脚本

人脸模糊处理工具的启动入口。

使用方法:
    python run_gui.py

或者:
    cd face_blur_gui
    python main.py
"""

import sys
import os

# 确保可以导入模块
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    from face_blur_gui.main import main
    main()
