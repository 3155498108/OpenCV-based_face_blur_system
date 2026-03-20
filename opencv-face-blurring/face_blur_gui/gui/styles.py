"""UI styles and themes for the application."""

# Modern dark theme stylesheet
DARK_STYLESHEET = """
QMainWindow {
    background-color: #2b2b2b;
}

QWidget {
    background-color: #2b2b2b;
    color: #ffffff;
    font-family: 'Segoe UI', Arial, sans-serif;
}

QTabWidget::pane {
    border: 1px solid #3d3d3d;
    background-color: #2b2b2b;
}

QTabBar::tab {
    background-color: #3d3d3d;
    color: #cccccc;
    padding: 10px 20px;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background-color: #0078d4;
    color: #ffffff;
}

QTabBar::tab:hover:!selected {
    background-color: #4d4d4d;
}

QPushButton {
    background-color: #0078d4;
    color: white;
    border: none;
    padding: 8px 20px;
    border-radius: 4px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #106ebe;
}

QPushButton:pressed {
    background-color: #005a9e;
}

QPushButton:disabled {
    background-color: #5c5c5c;
    color: #888888;
}

QPushButton#secondary {
    background-color: #3d3d3d;
}

QPushButton#secondary:hover {
    background-color: #4d4d4d;
}

QComboBox {
    background-color: #3d3d3d;
    color: white;
    border: 1px solid #555555;
    padding: 5px 10px;
    border-radius: 4px;
    min-width: 100px;
}

QComboBox:hover {
    border-color: #0078d4;
}

QComboBox::drop-down {
    border: none;
    padding-right: 10px;
}

QComboBox QAbstractItemView {
    background-color: #3d3d3d;
    color: white;
    selection-background-color: #0078d4;
    border: 1px solid #555555;
}

QSlider::groove:horizontal {
    height: 8px;
    background: #3d3d3d;
    border-radius: 4px;
}

QSlider::sub-page:horizontal {
    background: #0078d4;
    border-radius: 4px;
}

QSlider::handle:horizontal {
    background: #ffffff;
    width: 18px;
    margin: -5px 0;
    border-radius: 9px;
}

QSlider::handle:horizontal:hover {
    background: #e0e0e0;
}

QProgressBar {
    border: 1px solid #3d3d3d;
    border-radius: 4px;
    text-align: center;
    color: white;
}

QProgressBar::chunk {
    background-color: #0078d4;
    border-radius: 3px;
}

QLabel {
    color: #ffffff;
}

QLabel#title {
    font-size: 14px;
    font-weight: bold;
    color: #0078d4;
}

QLabel#subtitle {
    font-size: 11px;
    color: #aaaaaa;
}

QGroupBox {
    border: 1px solid #3d3d3d;
    border-radius: 5px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #0078d4;
}

QListWidget {
    background-color: #1e1e1e;
    border: 1px solid #3d3d3d;
    border-radius: 4px;
    color: #ffffff;
    padding: 5px;
}

QListWidget::item {
    padding: 5px;
    border-radius: 3px;
}

QListWidget::item:selected {
    background-color: #0078d4;
}

QListWidget::item:hover {
    background-color: #3d3d3d;
}

QScrollBar:vertical {
    background-color: #2b2b2b;
    width: 12px;
    border-radius: 6px;
}

QScrollBar::handle:vertical {
    background-color: #555555;
    border-radius: 6px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #666666;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QSplitter::handle {
    background-color: #3d3d3d;
}

QSplitter::handle:horizontal {
    width: 2px;
}

QSplitter::handle:vertical {
    height: 2px;
}

QMessageBox {
    background-color: #2b2b2b;
}

QMessageBox QLabel {
    color: #ffffff;
}

QMessageBox QPushButton {
    min-width: 80px;
}

QFileDialog {
    background-color: #2b2b2b;
}

QStatusBar {
    background-color: #1e1e1e;
    color: #aaaaaa;
}
"""

# Colors for drawing
COLORS = {
    'primary': '#0078d4',
    'success': '#28a745',
    'warning': '#ffc107',
    'danger': '#dc3545',
    'background': '#2b2b2b',
    'surface': '#3d3d3d',
    'text': '#ffffff',
    'text_secondary': '#aaaaaa',
}
