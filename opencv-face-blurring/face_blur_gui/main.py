"""
Face Blur GUI Application

A desktop application for blurring faces in images and videos using OpenCV.

Usage:
    python main.py

Requirements:
    - PyQt6
    - opencv-python
    - numpy
    - imutils
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

# Import main window directly to avoid relative import issues
try:
    from face_blur_gui.gui.main_window import MainWindow
except ImportError:
    # Fallback for running from project root
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from face_blur_gui.gui.main_window import MainWindow


def main():
    """Main entry point."""
    # Enable high DPI scaling
    try:
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
    except:
        pass  # Older Qt versions may not have this
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("人脸模糊处理工具")
    app.setApplicationVersion("1.0.0")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
