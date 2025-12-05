"""
Loading Indicator - Kuchiyose no Jutsu Style
Summoning seal formation with smoke effect
"""

import math
import random
from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient, QFont, QPainterPath


class SmokeParticle:
    """Single smoke particle for poof effect"""
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-5, -2)
        self.size = random.uniform(20, 50)
        self.max_size = self.size * 3
        self.opacity = 255
        self.growth_rate = random.uniform(2, 4)
        
    def update(self):
        """Update particle position and size"""
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1  # Gravity
        self.size += self.growth_rate
        self.opacity = max(0, self.opacity - 8)
        
        return self.opacity > 0


class KuchiyoseLoadingIndicator(QWidget):
    """
    Kuchiyose no Jutsu Loading Indicator
    Summoning seal formation with smoke effect
    """
    
    # States
    STATE_IDLE = 0
    STATE_SEAL_FORMING = 1
    STATE_SEAL_ACTIVE = 2
    STATE_SUMMONING = 3
    STATE_SMOKE = 4
    STATE_REVEAL = 5
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = self.STATE_IDLE
        self.progress = 0.0
        self.seal_rotation = 0
        self.smoke_particles = []
        self.mascot_scale = 0.0
        self.opacity = 1.0
        
        # Kanji characters for seal (simplified)
        self.seal_symbols = ["召", "喚", "術", "印"]
        
        # Timer for animation
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_animation)
        
        self.setStyleSheet("background: transparent;")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.hide()
        
    def start_loading(self):
        """Start loading animation"""
        if self.state != self.STATE_IDLE:
            return
            
        # Reset state
        self.state = self.STATE_SEAL_FORMING
        self.progress = 0.0
        self.seal_rotation = 0
        self.smoke_particles = []
        self.mascot_scale = 0.0
        self.opacity = 1.0
        
        self.show()
        self.raise_()
        self.timer.start(16)  # ~60 FPS
        
    def stop_loading(self):
        """Complete loading and trigger summoning"""
        if self.state in [self.STATE_SEAL_FORMING, self.STATE_SEAL_ACTIVE]:
            self.state = self.STATE_SUMMONING
            self.progress = 0.0
            
    def update_animation(self):
        """Update animation frame"""
        if self.state == self.STATE_SEAL_FORMING:
            # Seal gradually forms (0-70% of loading)
            self.progress += 0.015
            self.seal_rotation += 1
            
            if self.progress >= 1.0:
                self.state = self.STATE_SEAL_ACTIVE
                self.progress = 0.0
                
        elif self.state == self.STATE_SEAL_ACTIVE:
            # Seal is complete, spinning and glowing
            self.seal_rotation += 2
            
        elif self.state == self.STATE_SUMMONING:
            # Summoning activation (energy buildup)
            self.progress += 0.08
            self.seal_rotation += 5 + (self.progress * 10)  # Accelerating
            
            if self.progress >= 1.0:
                self.state = self.STATE_SMOKE
                self.progress = 0.0
                self.create_smoke_burst()
                
        elif self.state == self.STATE_SMOKE:
            # Smoke effect
            self.progress += 0.03
            
            # Update smoke particles
            self.smoke_particles = [p for p in self.smoke_particles if p.update()]
            
            # Add more smoke
            if self.progress < 0.5 and random.random() < 0.3:
                center_x = self.width() / 2
                center_y = self.height() / 2
                self.smoke_particles.append(
                    SmokeParticle(
                        center_x + random.uniform(-30, 30),
                        center_y + random.uniform(-30, 30)
                    )
                )
            
            if self.progress >= 1.0:
                self.state = self.STATE_REVEAL
                self.progress = 0.0
                
        elif self.state == self.STATE_REVEAL:
            # Mascot appears
            self.progress += 0.05
            self.mascot_scale = min(1.0, self.progress * 1.5)
            
            # Continue updating smoke
            self.smoke_particles = [p for p in self.smoke_particles if p.update()]
            
            if self.progress >= 1.0:
                QTimer.singleShot(300, self.fade_out)
                
        elif self.state == self.STATE_IDLE:
            self.timer.stop()
            self.hide()
            return
            
        self.update()
        
    def create_smoke_burst(self):
        """Create initial smoke burst"""
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Create multiple smoke particles
        for _ in range(15):
            self.smoke_particles.append(
                SmokeParticle(
                    center_x + random.uniform(-20, 20),
                    center_y + random.uniform(-20, 20)
                )
            )
        
    def fade_out(self):
        """Fade out animation"""
        self.opacity -= 0.1
        if self.opacity <= 0:
            self.state = self.STATE_IDLE
            self.timer.stop()
            self.hide()
        else:
            self.update()
            QTimer.singleShot(30, self.fade_out)
    
    def paintEvent(self, event):
        """Draw loading indicator"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Semi-transparent background
        if self.state != self.STATE_IDLE:
            painter.fillRect(self.rect(), QColor(255, 255, 255, 180))
        
        painter.setOpacity(self.opacity)
        
        if self.state in [self.STATE_SEAL_FORMING, self.STATE_SEAL_ACTIVE, self.STATE_SUMMONING]:
            self.draw_summoning_seal(painter, center_x, center_y)
            
        if self.state in [self.STATE_SMOKE, self.STATE_REVEAL]:
            self.draw_smoke(painter)
            
        if self.state == self.STATE_REVEAL:
            self.draw_mascot(painter, center_x, center_y)
            
        painter.end()
    
    def draw_summoning_seal(self, painter, x, y):
        """Draw the summoning seal"""
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.seal_rotation)
        
        # Progress determines how much of seal is visible
        visible_progress = min(1.0, self.progress if self.state == self.STATE_SEAL_FORMING else 1.0)
        
        # Glow effect for active state
        if self.state == self.STATE_SUMMONING:
            glow_alpha = int(100 + 100 * math.sin(self.progress * math.pi * 4))
            gradient = QRadialGradient(0, 0, 150)
            gradient.setColorAt(0, QColor(50, 50, 50, glow_alpha))
            gradient.setColorAt(1, QColor(50, 50, 50, 0))
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(0, 0), 150, 150)
        
        # Main circle
        if visible_progress > 0.1:
            pen_width = 3 if self.state != self.STATE_SUMMONING else 4
            painter.setPen(QPen(QColor(30, 30, 30), pen_width))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            
            # Outer circle
            circle_progress = min(1.0, (visible_progress - 0.1) / 0.2)
            if circle_progress > 0:
                span_angle = int(circle_progress * 360 * 16)
                painter.drawArc(QRectF(-100, -100, 200, 200), 90 * 16, -span_angle)
            
            # Inner circle
            if visible_progress > 0.3:
                circle_progress = min(1.0, (visible_progress - 0.3) / 0.2)
                if circle_progress > 0:
                    span_angle = int(circle_progress * 360 * 16)
                    painter.drawArc(QRectF(-70, -70, 140, 140), 90 * 16, -span_angle)
        
        # Radiating lines
        if visible_progress > 0.5:
            line_progress = min(1.0, (visible_progress - 0.5) / 0.3)
            num_lines = 8
            pen = QPen(QColor(30, 30, 30), 2)
            painter.setPen(pen)
            
            for i in range(num_lines):
                angle = (360 / num_lines) * i
                painter.save()
                painter.rotate(angle)
                
                # Draw line from inner to outer circle
                line_length = 30 * line_progress
                painter.drawLine(QPointF(70, 0), QPointF(70 + line_length, 0))
                
                painter.restore()
        
        # Center symbol
        if visible_progress > 0.7:
            symbol_progress = min(1.0, (visible_progress - 0.7) / 0.3)
            painter.setOpacity(symbol_progress)
            
            # Draw center circle
            painter.setBrush(QBrush(QColor(30, 30, 30)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(0, 0), 15, 15)
        
        # Kanji symbols at cardinal points
        if visible_progress > 0.8:
            kanji_progress = min(1.0, (visible_progress - 0.8) / 0.2)
            painter.setOpacity(kanji_progress)
            
            font = QFont("Arial", 20, QFont.Weight.Bold)
            painter.setFont(font)
            painter.setPen(QPen(QColor(30, 30, 30)))
            
            positions = [(0, -85), (85, 0), (0, 85), (-85, 0)]
            for i, (px, py) in enumerate(positions):
                if i < len(self.seal_symbols):
                    painter.save()
                    painter.translate(px, py)
                    painter.rotate(-self.seal_rotation)  # Keep kanji upright
                    
                    # Center the text
                    rect = QRectF(-20, -20, 40, 40)
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.seal_symbols[i])
                    
                    painter.restore()
        
        painter.restore()
    
    def draw_smoke(self, painter):
        """Draw smoke particles"""
        for particle in self.smoke_particles:
            gradient = QRadialGradient(particle.x, particle.y, particle.size)
            gradient.setColorAt(0, QColor(240, 240, 240, particle.opacity))
            gradient.setColorAt(0.5, QColor(220, 220, 220, particle.opacity // 2))
            gradient.setColorAt(1, QColor(200, 200, 200, 0))
            
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(particle.x, particle.y), 
                              particle.size, particle.size)
    
    def draw_mascot(self, painter, x, y):
        """Draw cute mascot character (chibi style)"""
        if self.mascot_scale <= 0:
            return
            
        painter.save()
        painter.translate(x, y)
        
        scale = self.mascot_scale
        painter.scale(scale, scale)
        
        # Body (rounded rectangle)
        painter.setPen(QPen(QColor(30, 30, 30), 3))
        painter.setBrush(QBrush(QColor(50, 50, 50)))
        painter.drawRoundedRect(QRectF(-30, -20, 60, 50), 15, 15)
        
        # Head (circle)
        painter.setBrush(QBrush(QColor(60, 60, 60)))
        painter.drawEllipse(QPointF(0, -40), 35, 35)
        
        # Eyes (^_^ style)
        painter.setPen(QPen(QColor(30, 30, 30), 2))
        
        # Left eye (arc)
        path_left = QPainterPath()
        path_left.moveTo(-20, -45)
        path_left.quadTo(-15, -40, -10, -45)
        painter.drawPath(path_left)
        
        # Right eye (arc)
        path_right = QPainterPath()
        path_right.moveTo(10, -45)
        path_right.quadTo(15, -40, 20, -45)
        painter.drawPath(path_right)
        
        # Mouth (smile)
        path_mouth = QPainterPath()
        path_mouth.moveTo(-15, -30)
        path_mouth.quadTo(0, -25, 15, -30)
        painter.drawPath(path_mouth)
        
        # Arms
        painter.setPen(QPen(QColor(30, 30, 30), 3))
        painter.setBrush(QBrush(QColor(50, 50, 50)))
        
        # Left arm
        painter.drawEllipse(QPointF(-35, 0), 8, 15)
        
        # Right arm
        painter.drawEllipse(QPointF(35, 0), 8, 15)
        
        # Legs
        # Left leg
        painter.drawEllipse(QPointF(-15, 35), 10, 12)
        
        # Right leg
        painter.drawEllipse(QPointF(15, 35), 10, 12)
        
        # Browser symbol on chest (W for Web)
        font = QFont("Arial", 16, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QPen(QColor(255, 255, 255)))
        painter.drawText(QRectF(-20, -10, 40, 30), 
                        Qt.AlignmentFlag.AlignCenter, "W")
        
        painter.restore()
    
    def resizeEvent(self, event):
        """Handle resize"""
        super().resizeEvent(event)