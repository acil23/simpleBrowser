"""
Search Overlay Component - Bio-Luminescent Web
Organic glowing search bar with bioluminescent effect
"""

import math
import random
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QPointF
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QLabel
from PyQt6.QtGui import (QPainter, QColor, QPen, QBrush, QRadialGradient, 
                         QPainterPath, QLinearGradient, QFont)
from enhanced_search import EnhancedSearchBar, SearchEngineManager


class BioluminescentFiber:
    """Single glowing fiber strand"""
    
    def __init__(self, x, y, length):
        self.x = x
        self.y = y
        self.length = length
        self.angle = random.uniform(0, 360)
        self.wave_offset = random.uniform(0, 2 * math.pi)
        self.wave_speed = random.uniform(0.02, 0.05)
        self.brightness = random.uniform(0.5, 1.0)
        self.brightness_direction = random.choice([-1, 1])
        
    def update(self):
        """Update fiber animation"""
        self.wave_offset += self.wave_speed
        self.brightness += self.brightness_direction * 0.01
        
        # Reverse brightness direction at limits
        if self.brightness >= 1.0 or self.brightness <= 0.3:
            self.brightness_direction *= -1


class SearchOverlay(QWidget):
    """
    Bio-Luminescent search overlay
    Organic glowing search bar with living fibers
    """
    
    search_submitted = pyqtSignal(str)
    url_edited = pyqtSignal(str)
    
    def __init__(self, history_manager=None, bookmark_manager=None, parent=None):
        super().__init__(parent)
        self.history_manager = history_manager
        self.bookmark_manager = bookmark_manager

        self.is_url_mode = False  # Track if editing URL or searching
        self.fibers = []
        self.glow_pulse = 0.0
        self.setup_ui()
        self.setup_animation()
        
    def setup_ui(self):
        """Initialize search overlay UI"""
        self.setStyleSheet("background: transparent;")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Container for centering
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        container_layout = QVBoxLayout()
        # Sesuaikan margin agar widget baru terlihat rapi
        container_layout.setContentsMargins(150, 0, 150, 0)
        
        # [UBAH] Ganti QLineEdit manual dengan EnhancedSearchBar
        self.search_bar = EnhancedSearchBar(self.history_manager, self.bookmark_manager)
        
        # Hubungkan sinyal dari EnhancedSearchBar ke method handler kita
        self.search_bar.search_submitted.connect(self.on_enhanced_submit)
        
        # Hint label
        self.hint_label = QLabel("Press ESC to cancel • TAB to cycle engines")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setStyleSheet("""
            QLabel {
                color: rgba(100, 255, 200, 180);
                font-size: 12px;
                margin-top: 15px;
                background: transparent;
            }
        """)
        
        container_layout.addStretch()
        container_layout.addWidget(self.search_bar) # Masukkan search bar baru
        container_layout.addWidget(self.hint_label)
        container_layout.addStretch()
        
        container.setLayout(container_layout)
        layout.addWidget(container)
        self.setLayout(layout)
        
        self.hide()
    # [BARU] Handler untuk menerima input dari EnhancedSearchBar
    def on_enhanced_submit(self, query):
        if self.is_url_mode:
            self.url_edited.emit(query)
        else:
            self.search_submitted.emit(query)
        
        # Bersihkan dan sembunyikan
        self.search_bar.search_input.clear()
        self.search_bar.autocomplete.hide()
        self.hide_search()
        
    def setup_animation(self):
        """Setup animation timer for fibers"""
        self.create_fibers()
        
        self.anim_timer = QTimer()
        self.anim_timer.timeout.connect(self.animate)
        
    def create_fibers(self):
        """Create fiber strands"""
        self.fibers = []
        # Create fibers along the search bar
        num_fibers = 30
        for i in range(num_fibers):
            x_offset = (i / num_fibers) * 600 - 300  # Spread along width
            y_offset = random.uniform(-10, 10)
            length = random.uniform(15, 35)
            self.fibers.append(BioluminescentFiber(x_offset, y_offset, length))
    
    def animate(self):
        """Update animation frame"""
        for fiber in self.fibers:
            fiber.update()
        
        self.glow_pulse += 0.05
        self.update()
    
    def submit_search(self):
        """Submit search query or URL edit"""
        query = self.search_input.text().strip()
        if query:
            if self.is_url_mode:
                self.url_edited.emit(query)
            else:
                self.search_submitted.emit(query)
            self.search_input.clear()
            self.hide_search()
    
    def show_search(self, prefill_text=None, is_url_mode=False):
        self.is_url_mode = is_url_mode
        self.show()
        self.raise_()
        
        if prefill_text:
            self.search_bar.search_input.setText(prefill_text)
            self.search_bar.search_input.selectAll()
        else:
            self.search_bar.search_input.clear()
            
        self.search_bar.search_input.setFocus()
        self.anim_timer.start(30)
    
    def hide_search(self):
        self.search_bar.search_input.clear()
        self.search_bar.autocomplete.hide()
        self.anim_timer.stop()
        self.hide()
        
    def keyPressEvent(self, event):
        """Handle keyboard events"""
        if event.key() == Qt.Key.Key_Escape:
            self.hide_search()
        else:
            super().keyPressEvent(event)
    
    def paintEvent(self, event):
        """Draw bio-luminescent effects"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        if not self.isVisible():
            return
        
        # Draw dark background overlay
        painter.fillRect(self.rect(), QColor(10, 20, 25, 220)) # Sedikit lebih gelap
        
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Draw background glow (TETAP ADA agar efek glow di belakang search bar tetap terlihat)
        self.draw_background_glow(painter, center_x, center_y)
        
        # [PENTING] draw_organic_bar KITA HAPUS/KOMENTAR
        # Alasannya: EnhancedSearchBar sudah punya border dan background sendiri.
        # Jika organic bar digambar, akan menumpuk dan terlihat aneh.
        # self.draw_organic_bar(painter, center_x, center_y) 
        
        # Draw fibers (TETAP ADA untuk efek visual di background)
        self.draw_fibers(painter, center_x, center_y)
        
        # Draw text label (TETAP ADA)
        self.draw_label(painter, center_x, center_y - 100)
        
        painter.end()
    
    def draw_background_glow(self, painter, x, y):
        """Draw ambient background glow"""
        # Multiple layers of glow
        for i in range(3):
            radius = 400 - i * 100
            gradient = QRadialGradient(x, y, radius)
            
            alpha = int(20 - i * 5)
            gradient.setColorAt(0, QColor(0, 150, 150, alpha))
            gradient.setColorAt(0.5, QColor(0, 200, 180, alpha // 2))
            gradient.setColorAt(1, QColor(0, 255, 200, 0))
            
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(x, y), radius, radius)
    
    def draw_organic_bar(self, painter, x, y):
        """Draw organic gel-like search bar"""
        # Create organic curved shape
        path = QPainterPath()
        
        # Organic wave parameters
        width = 600
        height = 60
        wave_amplitude = 8
        
        # Start point
        start_x = x - width / 2
        start_y = y
        
        # Create wavy organic shape
        path.moveTo(start_x, start_y)
        
        # Top curve
        for i in range(int(width)):
            px = start_x + i
            wave = math.sin((i / width) * math.pi * 4 + self.glow_pulse) * wave_amplitude
            py = start_y - height / 2 + wave
            path.lineTo(px, py)
        
        # Right curve
        for i in range(int(height)):
            py = start_y - height / 2 + i
            wave = math.sin((i / height) * math.pi * 2 + self.glow_pulse) * wave_amplitude
            px = start_x + width + wave
            path.lineTo(px, py)
        
        # Bottom curve
        for i in range(int(width), 0, -1):
            px = start_x + i
            wave = math.sin((i / width) * math.pi * 4 + self.glow_pulse + math.pi) * wave_amplitude
            py = start_y + height / 2 + wave
            path.lineTo(px, py)
        
        # Left curve
        for i in range(int(height), 0, -1):
            py = start_y - height / 2 + i
            wave = math.sin((i / height) * math.pi * 2 + self.glow_pulse + math.pi) * wave_amplitude
            px = start_x + wave
            path.lineTo(px, py)
        
        path.closeSubpath()
        
        # Outer glow
        painter.setPen(QPen(QColor(100, 255, 200, 150), 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        
        # Gel-like fill with gradient
        gradient = QLinearGradient(x, y - height / 2, x, y + height / 2)
        gradient.setColorAt(0, QColor(0, 80, 80, 100))
        gradient.setColorAt(0.5, QColor(0, 120, 100, 80))
        gradient.setColorAt(1, QColor(0, 80, 80, 100))
        
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(gradient))
        painter.drawPath(path)
        
        # Inner highlight for glass effect
        painter.setPen(QPen(QColor(150, 255, 255, 100), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        
        inner_path = QPainterPath()
        inner_path.moveTo(start_x + 20, start_y - height / 3)
        inner_path.lineTo(start_x + width - 20, start_y - height / 3)
        painter.drawPath(inner_path)
    
    def draw_fibers(self, painter, x, y):
        """Draw bioluminescent fiber strands"""
        for fiber in self.fibers:
            # Calculate fiber position
            fx = x + fiber.x
            fy = y + fiber.y
            
            # Wave effect
            wave = math.sin(fiber.wave_offset) * 5
            
            # Fiber color with brightness variation
            alpha = int(150 * fiber.brightness)
            color = QColor(100, 255, 200, alpha)
            
            # Draw fiber as a glowing line
            painter.setPen(QPen(color, 2))
            
            end_x = fx + math.cos(math.radians(fiber.angle)) * fiber.length
            end_y = fy + math.sin(math.radians(fiber.angle)) * fiber.length + wave
            
            painter.drawLine(QPointF(fx, fy), QPointF(end_x, end_y))
            
            # Draw glow at fiber ends
            gradient = QRadialGradient(end_x, end_y, 8)
            gradient.setColorAt(0, QColor(100, 255, 200, int(200 * fiber.brightness)))
            gradient.setColorAt(1, QColor(100, 255, 200, 0))
            
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(end_x, end_y), 6, 6)
    
    def draw_label(self, painter, x, y):
        """Draw text label above search bar"""
        font = QFont("Arial", 16, QFont.Weight.Bold)
        painter.setFont(font)
        
        # Glow effect on text
        glow_color = QColor(100, 255, 200, 100)
        painter.setPen(QPen(glow_color, 3))
        
        text = "Edit URL" if self.is_url_mode else "Search here"
        
        # Draw glow
        for offset in [(1, 1), (-1, -1), (1, -1), (-1, 1)]:
            painter.drawText(int(x + offset[0] - 60), int(y + offset[1]), text)
        
        # Draw main text
        painter.setPen(QPen(QColor(150, 255, 220)))
        painter.drawText(int(x - 60), int(y), text)
    
    def draw_search_icon(self, painter, x, y):
        """Draw organic search icon (glowing node)"""
        # Pulsing glow
        pulse = abs(math.sin(self.glow_pulse))
        radius = 12 + pulse * 4
        
        # Outer glow
        gradient = QRadialGradient(x, y, radius * 2)
        gradient.setColorAt(0, QColor(100, 255, 200, int(150 * pulse)))
        gradient.setColorAt(1, QColor(100, 255, 200, 0))
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(x, y), radius * 2, radius * 2)
        
        # Core
        painter.setBrush(QBrush(QColor(150, 255, 220, 200)))
        painter.setPen(QPen(QColor(100, 255, 200, 255), 2))
        painter.drawEllipse(QPointF(x, y), radius, radius)
        
        # Connecting fibers to center
        for angle in [0, 90, 180, 270]:
            rad = math.radians(angle)
            end_x = x + math.cos(rad) * (radius + 10)
            end_y = y + math.sin(rad) * (radius + 10)
            
            painter.setPen(QPen(QColor(100, 255, 200, 150), 2))
            painter.drawLine(QPointF(x, y), QPointF(end_x, end_y))