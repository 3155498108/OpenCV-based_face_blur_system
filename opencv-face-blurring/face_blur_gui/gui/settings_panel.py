"""Settings panel for configuring blur options."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QSlider, QSpinBox, QDoubleSpinBox,
    QGroupBox, QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSignal


class SettingsPanel(QWidget):
    """Panel for configuring face blur settings."""
    
    # Signals emitted when settings change
    method_changed = pyqtSignal(str)           # 'simple' or 'pixelated'
    factor_changed = pyqtSignal(float)         # Blur factor
    blocks_changed = pyqtSignal(int)           # Pixel blocks
    confidence_changed = pyqtSignal(float)     # Detection confidence
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        """Initialize the UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # Blur Method Group
        method_group = QGroupBox("模糊方式")
        method_layout = QVBoxLayout(method_group)
        
        self.method_combo = QComboBox()
        self.method_combo.addItem("高斯模糊", "simple")
        self.method_combo.addItem("像素化", "pixelated")
        self.method_combo.currentIndexChanged.connect(self._on_method_changed)
        method_layout.addWidget(self.method_combo)
        
        layout.addWidget(method_group)
        
        # Simple Blur Settings
        self.simple_group = QGroupBox("高斯模糊设置")
        simple_layout = QGridLayout(self.simple_group)
        
        simple_layout.addWidget(QLabel("模糊强度:"), 0, 0)
        self.factor_slider = QSlider(Qt.Orientation.Horizontal)
        self.factor_slider.setRange(10, 100)  # 1.0 to 10.0
        self.factor_slider.setValue(30)       # Default 3.0
        self.factor_slider.valueChanged.connect(self._on_factor_changed)
        simple_layout.addWidget(self.factor_slider, 0, 1)
        
        self.factor_label = QLabel("3.0")
        self.factor_label.setMinimumWidth(40)
        simple_layout.addWidget(self.factor_label, 0, 2)
        
        layout.addWidget(self.simple_group)
        
        # Pixelated Settings
        self.pixelated_group = QGroupBox("像素化设置")
        pixelated_layout = QGridLayout(self.pixelated_group)
        
        pixelated_layout.addWidget(QLabel("像素块数:"), 0, 0)
        self.blocks_slider = QSlider(Qt.Orientation.Horizontal)
        self.blocks_slider.setRange(5, 100)
        self.blocks_slider.setValue(20)
        self.blocks_slider.valueChanged.connect(self._on_blocks_changed)
        pixelated_layout.addWidget(self.blocks_slider, 0, 1)
        
        self.blocks_label = QLabel("20")
        self.blocks_label.setMinimumWidth(40)
        pixelated_layout.addWidget(self.blocks_label, 0, 2)
        
        layout.addWidget(self.pixelated_group)
        
        # Detection Settings
        detection_group = QGroupBox("检测设置")
        detection_layout = QGridLayout(detection_group)
        
        detection_layout.addWidget(QLabel("置信度阈值:"), 0, 0)
        self.confidence_slider = QSlider(Qt.Orientation.Horizontal)
        self.confidence_slider.setRange(10, 99)  # 0.1 to 0.99
        self.confidence_slider.setValue(50)      # Default 0.5
        self.confidence_slider.valueChanged.connect(self._on_confidence_changed)
        detection_layout.addWidget(self.confidence_slider, 0, 1)
        
        self.confidence_label = QLabel("0.5")
        self.confidence_label.setMinimumWidth(40)
        detection_layout.addWidget(self.confidence_label, 0, 2)
        
        layout.addWidget(detection_group)
        
        # Add stretch to push everything to top
        layout.addStretch()
        
        # Initialize visibility
        self._update_method_visibility()
    
    def _on_method_changed(self, index):
        """Handle blur method change."""
        method = self.method_combo.currentData()
        self._update_method_visibility()
        self.method_changed.emit(method)
    
    def _update_method_visibility(self):
        """Update UI based on selected method."""
        method = self.method_combo.currentData()
        if method == "simple":
            self.simple_group.setVisible(True)
            self.pixelated_group.setVisible(False)
        else:
            self.simple_group.setVisible(False)
            self.pixelated_group.setVisible(True)
    
    def _on_factor_changed(self, value):
        """Handle blur factor change."""
        factor = value / 10.0
        self.factor_label.setText(f"{factor:.1f}")
        self.factor_changed.emit(factor)
    
    def _on_blocks_changed(self, value):
        """Handle pixel blocks change."""
        self.blocks_label.setText(str(value))
        self.blocks_changed.emit(value)
    
    def _on_confidence_changed(self, value):
        """Handle confidence threshold change."""
        confidence = value / 100.0
        self.confidence_label.setText(f"{confidence:.2f}")
        self.confidence_changed.emit(confidence)
    
    # Public getter methods
    def get_method(self) -> str:
        """Get current blur method."""
        return self.method_combo.currentData()
    
    def get_factor(self) -> float:
        """Get current blur factor."""
        return self.factor_slider.value() / 10.0
    
    def get_blocks(self) -> int:
        """Get current pixel blocks."""
        return self.blocks_slider.value()
    
    def get_confidence(self) -> float:
        """Get current confidence threshold."""
        return self.confidence_slider.value() / 100.0
    
    def set_confidence(self, confidence: float):
        """Set confidence threshold."""
        self.confidence_slider.setValue(int(confidence * 100))
