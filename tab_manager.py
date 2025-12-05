"""
Tab Manager Component - Fluidic Matrix Style
Liquid UI with floating bubble tabs
"""

import math
import random
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QPointF, QRectF
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, 
                             QScrollArea, QStackedWidget, QHBoxLayout)
from PyQt6.QtGui import (QPainter, QColor, QPen, QBrush, QRadialGradient, 
                         QFont, QPainterPath, QLinearGradient)
from config import SIDEBAR_WIDTH, DARK_THEME


class FluidParticle:
    """Floating particle in fluid background"""
    
    def __init__(self, width, height):
        self.x = random.uniform(0, width)
        self.y = random.uniform(0, height)
        self.vx = random.uniform(-0.3, 0.3)
        self.vy = random.uniform(-0.5, 0.5)
        self.size = random.uniform(2, 6)
        self.opacity = random.uniform(0.3, 0.8)
        self.width = width
        self.height = height
        
    def update(self):
        """Update particle position"""
        self.x += self.vx
        self.y += self.vy
        
        # Wrap around edges
        if self.x < 0:
            self.x = self.width
        elif self.x > self.width:
            self.x = 0
            
        if self.y < 0:
            self.y = self.height
        elif self.y > self.height:
            self.y = 0


class RippleEffect:
    """Ripple effect when tab is closed"""
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 0
        self.max_radius = 80
        self.opacity = 1.0
        
    def update(self):
        """Update ripple animation"""
        self.radius += 3
        self.opacity = max(0, 1.0 - (self.radius / self.max_radius))
        return self.radius < self.max_radius


class TabBubble(QPushButton):
    """Bubble-style tab button"""
    
    close_requested = pyqtSignal(int)
    drag_position_changed = pyqtSignal(int, int)  # index, new_y_pos
    context_menu_requested = pyqtSignal(int, object) # index, global_pos
    
    def __init__(self, title="New Tab", index=0):
        super().__init__()
        self.tab_index = index
        self.tab_title = title
        self.is_hovered = False
        self.is_dragging = False
        self.drag_start_pos = None
        self.original_y = 0
        self.float_offset = random.uniform(0, 2 * math.pi)
        self.float_speed = random.uniform(0.02, 0.04)
        
        self.setFixedHeight(60)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        # [BARU] State untuk visual
        self.is_pinned = False
        self.is_suspended = False
        
        # Remove default styling
        self.setStyleSheet("background: transparent; border: none; color: transparent;")
    
    def mousePressEvent(self, event):
        """Handle mouse press for drag start or close button"""
        if event.button() == Qt.MouseButton.LeftButton:
            # Check if clicked on close button
            if self.is_hovered:
                float_y = math.sin(self.float_offset) * 3
                center_x = self.width() / 2
                center_y = self.height() / 2 + float_y
                bubble_width = self.width() - 30
                
                close_x = center_x + bubble_width / 2 - 20
                close_y = center_y
                
                click_pos = event.pos()
                distance = math.sqrt((click_pos.x() - close_x) ** 2 + (click_pos.y() - close_y) ** 2)
                
                if distance < 10:  # Clicked on close button
                    self.close_requested.emit(self.tab_index)
                    return
            
            # Normal drag start
            self.drag_start_pos = event.globalPosition().toPoint()
            self.original_y = self.y()
        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        """Handle drag movement"""
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        
        if self.drag_start_pos is None:
            return
        
        # Check if drag threshold exceeded
        current_pos = event.globalPosition().toPoint()
        if (current_pos - self.drag_start_pos).manhattanLength() < 15:
            return
        
        if not self.is_dragging:
            self.is_dragging = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.setStyleSheet("background: rgba(100, 255, 200, 50); border: 2px solid rgba(100, 255, 200, 150); border-radius: 15px;")
        
        # Calculate new position
        delta_y = current_pos.y() - self.drag_start_pos.y()
        new_y = self.original_y + delta_y
        
        # Emit signal for reordering
        self.drag_position_changed.emit(self.tab_index, new_y)
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release"""
        if self.is_dragging:
            self.is_dragging = False
            self.setStyleSheet("background: transparent; border: none; color: transparent;")
        
        self.drag_start_pos = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        super().mouseReleaseEvent(event)
    
    # [BARU] Tambahkan method ini untuk menangani klik kanan
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.context_menu_requested.emit(self.tab_index, event.globalPosition().toPoint())
        else:
            # Panggil logika lama untuk klik kiri (drag/close)
            super().mousePressEvent(event)
        
    def update_float(self, time):
        """Update floating animation"""
        self.float_offset += self.float_speed
        
    def enterEvent(self, event):
        """Mouse enter"""
        self.is_hovered = True
        self.update()
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        """Mouse leave"""
        self.is_hovered = False
        self.update()
        super().leaveEvent(event)
    
    def set_title(self, title):
        """Update tab title"""
        self.tab_title = title
        self.update()
    
    def paintEvent(self, event):
        """Custom paint for bubble effect"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get bubble position with float effect
        float_y = math.sin(self.float_offset) * 3
        center_x = self.width() / 2
        center_y = self.height() / 2 + float_y
        
        # Bubble size
        bubble_width = self.width() - 30
        bubble_height = 45
        
        # Glow effect (stronger when active or hovered)
        glow_alpha = 80 if self.isChecked() else (50 if self.is_hovered else 30)
        gradient = QRadialGradient(center_x, center_y, bubble_width / 2)
        gradient.setColorAt(0, QColor(100, 255, 200, glow_alpha))
        gradient.setColorAt(1, QColor(100, 255, 200, 0))
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(center_x, center_y), 
                           bubble_width / 2 + 10, bubble_height / 2 + 10)
        
        # Draw bubble shape
        bubble_rect = QRectF(center_x - bubble_width / 2, center_y - bubble_height / 2,
                            bubble_width, bubble_height)
        
        # Bubble fill (glass-like)
        fill_gradient = QLinearGradient(center_x, center_y - bubble_height / 2,
                                       center_x, center_y + bubble_height / 2)
        
        if self.isChecked():
            fill_gradient.setColorAt(0, QColor(80, 200, 180, 120))
            fill_gradient.setColorAt(1, QColor(60, 150, 140, 100))
        else:
            fill_gradient.setColorAt(0, QColor(60, 160, 150, 80))
            fill_gradient.setColorAt(1, QColor(40, 120, 110, 60))
        
        painter.setBrush(QBrush(fill_gradient))
        
        # Bubble border
        border_color = QColor(120, 255, 220, 200 if self.isChecked() else 150)
        painter.setPen(QPen(border_color, 2 if self.isChecked() else 1))
        
        painter.drawRoundedRect(bubble_rect, bubble_height / 2, bubble_height / 2)
        
        # Highlight effect (top-left)
        highlight = QRadialGradient(center_x - bubble_width / 4, 
                                   center_y - bubble_height / 4, 
                                   bubble_width / 3)
        highlight.setColorAt(0, QColor(255, 255, 255, 60))
        highlight.setColorAt(1, QColor(255, 255, 255, 0))
        
        painter.setBrush(QBrush(highlight))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(center_x - bubble_width / 4, center_y - bubble_height / 4),
                           bubble_width / 3, bubble_height / 3)
        
        # Draw tab number and title
        painter.setPen(QPen(QColor(200, 255, 240)))
        font = QFont("Arial", 10, QFont.Weight.Bold)
        painter.setFont(font)
        
        # Tab number
        number_text = f"{self.tab_index + 1}"
        painter.drawText(QRectF(center_x - bubble_width / 2 + 10, center_y - 10, 20, 20),
                        Qt.AlignmentFlag.AlignCenter, number_text)
        
        # Tab title (shortened)
        title_font = QFont("Arial", 9)
        painter.setFont(title_font)
        
        short_title = self.tab_title[:18]
        if len(self.tab_title) > 18:
            short_title += "..."
        
        painter.drawText(QRectF(center_x - bubble_width / 2 + 35, center_y - 10,
                               bubble_width - 70, 20),
                        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                        short_title)
        
        # Close button (X) on hover
        if self.is_hovered and len(self.parent().parent().parent().findChildren(TabBubble)) > 1:
            close_x = center_x + bubble_width / 2 - 20
            close_y = center_y
            
            # Close button circle
            painter.setPen(QPen(QColor(255, 100, 100, 150), 2))
            painter.setBrush(QBrush(QColor(200, 50, 50, 100)))
            painter.drawEllipse(QPointF(close_x, close_y), 8, 8)
            
            # X mark
            painter.setPen(QPen(QColor(255, 255, 255), 2))
            painter.drawLine(QPointF(close_x - 4, close_y - 4), QPointF(close_x + 4, close_y + 4))
            painter.drawLine(QPointF(close_x - 4, close_y + 4), QPointF(close_x + 4, close_y - 4))
        
        # Draw Status Icons (Pin / Suspend)
        icon_x = self.width() / 2 + (self.width() - 30) / 2 - 25 # Kanan bubble
        icon_y = self.height() / 2 + math.sin(self.float_offset) * 3 + 5
        
        painter.setFont(QFont("Arial", 8))
        
        if self.is_pinned:
            painter.setPen(QPen(QColor(255, 200, 100))) # Orange untuk pin
            painter.drawText(int(icon_x), int(icon_y), "📌")
            icon_x -= 15 # Geser kiri kalau ada ikon lagi
            
        if self.is_suspended:
            painter.setPen(QPen(QColor(150, 150, 255))) # Biru pucat untuk sleep
            painter.drawText(int(icon_x), int(icon_y), "💤")
        
        painter.end()


class ControlButton(QPushButton):
    """Fluid-style control button"""
    
    def __init__(self, icon_text="", parent=None):
        super().__init__(icon_text, parent)
        self.icon_text = icon_text
        self.is_hovered = False
        
        self.setFixedSize(50, 50)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("background: transparent; border: none; color: transparent;")
        
    def enterEvent(self, event):
        self.is_hovered = True
        self.update()
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        self.is_hovered = False
        self.update()
        super().leaveEvent(event)
    
    def paintEvent(self, event):
        """Custom paint for fluid button"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        center_x = self.width() / 2
        center_y = self.height() / 2
        radius = 18
        
        # Glow
        glow_alpha = 60 if self.is_hovered else 30
        gradient = QRadialGradient(center_x, center_y, radius + 10)
        gradient.setColorAt(0, QColor(100, 255, 200, glow_alpha))
        gradient.setColorAt(1, QColor(100, 255, 200, 0))
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(center_x, center_y), radius + 10, radius + 10)
        
        # Button circle
        fill_gradient = QRadialGradient(center_x, center_y, radius)
        fill_gradient.setColorAt(0, QColor(80, 200, 180, 100))
        fill_gradient.setColorAt(1, QColor(60, 150, 140, 80))
        
        painter.setBrush(QBrush(fill_gradient))
        painter.setPen(QPen(QColor(120, 255, 220, 180), 2))
        painter.drawEllipse(QPointF(center_x, center_y), radius, radius)
        
        # Icon
        painter.setPen(QPen(QColor(200, 255, 240)))
        font = QFont("Arial", 16, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(QRectF(0, 0, self.width(), self.height()),
                        Qt.AlignmentFlag.AlignCenter, self.icon_text)
        
        painter.end()


class TabSidebar(QWidget):
    """Fluidic sidebar with floating bubble tabs"""
    
    tab_selected = pyqtSignal(int)
    tab_closed = pyqtSignal(int)
    tab_moved = pyqtSignal(int, int)  # from_index, to_index
    home_clicked = pyqtSignal()
    back_clicked = pyqtSignal()
    forward_clicked = pyqtSignal()
    new_tab_clicked = pyqtSignal()
    context_menu_requested = pyqtSignal(int, object)
    
    def __init__(self):
        super().__init__()
        self.tab_buttons = []
        self.fluid_particles = []
        self.ripples = []
        self.animation_time = 0
        self.dragging_tab = None
        
        self.setup_ui()
        self.setup_animation()
        
    def setup_ui(self):
        """Initialize sidebar UI"""
        self.setFixedWidth(SIDEBAR_WIDTH)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Top control panel
        top_panel = QWidget()
        top_panel.setFixedHeight(70)
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(10, 10, 10, 10)
        
        self.back_btn = ControlButton("◀")
        self.home_btn = ControlButton("⌂")
        self.forward_btn = ControlButton("▶")
        
        self.back_btn.clicked.connect(self.back_clicked.emit)
        self.home_btn.clicked.connect(self.home_clicked.emit)
        self.forward_btn.clicked.connect(self.forward_clicked.emit)
        
        top_layout.addWidget(self.back_btn)
        top_layout.addWidget(self.home_btn)
        top_layout.addWidget(self.forward_btn)
        top_panel.setLayout(top_layout)
        
        # Scroll area for tabs
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.tab_container = QWidget()
        self.tab_layout = QVBoxLayout()
        self.tab_layout.setContentsMargins(10, 10, 10, 10)
        self.tab_layout.setSpacing(5)
        self.tab_layout.addStretch()
        self.tab_container.setLayout(self.tab_layout)
        
        scroll.setWidget(self.tab_container)
        
        # Bottom new tab button
        bottom_panel = QWidget()
        bottom_panel.setFixedHeight(70)
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(10, 10, 10, 10)
        
        self.new_tab_btn = ControlButton("+")
        self.new_tab_btn.setFixedSize(60, 60)
        self.new_tab_btn.clicked.connect(self.new_tab_clicked.emit)
        
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.new_tab_btn)
        bottom_layout.addStretch()
        bottom_panel.setLayout(bottom_layout)
        
        layout.addWidget(top_panel)
        layout.addWidget(scroll)
        layout.addWidget(bottom_panel)
        
        self.setLayout(layout)
        
    def setup_animation(self):
        """Setup fluid animation"""
        # Create fluid particles
        for _ in range(40):
            self.fluid_particles.append(
                FluidParticle(self.width(), self.height())
            )
        
        # Animation timer
        self.anim_timer = QTimer()
        self.anim_timer.timeout.connect(self.animate)
        self.anim_timer.start(30)  # ~33 FPS
        
    def animate(self):
        """Update animations"""
        self.animation_time += 0.05
        
        # Update fluid particles
        for particle in self.fluid_particles:
            particle.update()
        
        # Update tab float animations
        for btn in self.tab_buttons:
            btn.update_float(self.animation_time)
        
        # Update ripples
        self.ripples = [r for r in self.ripples if r.update()]
        
        self.update()
        
    def add_tab_button(self, title="New Tab"):
        """Add new tab button"""
        index = len(self.tab_buttons)
        btn = TabBubble(title, index)
        btn.clicked.connect(lambda: self.tab_selected.emit(btn.tab_index))
        btn.drag_position_changed.connect(self.handle_drag_position)
        btn.close_requested.connect(self.tab_closed.emit)

        btn.context_menu_requested.connect(self.context_menu_requested.emit)
        
        # Insert before stretch
        self.tab_layout.insertWidget(self.tab_layout.count() - 1, btn)
        self.tab_buttons.append(btn)
        
        return btn

    # [BARU] Method untuk update status visual dari main.py
    def update_tab_status(self, index, is_pinned=None, is_suspended=None):
        if 0 <= index < len(self.tab_buttons):
            btn = self.tab_buttons[index]
            changed = False
            
            if is_pinned is not None:
                btn.is_pinned = is_pinned
                changed = True
                
            if is_suspended is not None:
                btn.is_suspended = is_suspended
                changed = True
                
            if changed:
                btn.update() # Redraw bubble
    
    def handle_drag_position(self, from_index, new_y):
        """Handle drag position change for reordering"""
        if from_index < 0 or from_index >= len(self.tab_buttons):
            return
        
        # Calculate which position the tab should move to
        dragged_btn = self.tab_buttons[from_index]
        target_index = from_index
        
        # Find the target index based on Y position
        for i, btn in enumerate(self.tab_buttons):
            if i == from_index:
                continue
            
            btn_center_y = btn.y() + btn.height() / 2
            
            if new_y < btn_center_y and i < from_index:
                target_index = i
                break
            elif new_y > btn_center_y and i > from_index:
                target_index = i
        
        # If target changed, move the tab
        if target_index != from_index:
            self.move_tab(from_index, target_index)
    
    def move_tab(self, from_index, to_index):
        """Move tab from one position to another"""
        if from_index == to_index:
            return
        
        if not (0 <= from_index < len(self.tab_buttons) and 0 <= to_index < len(self.tab_buttons)):
            return
        
        # Move button in layout
        btn = self.tab_buttons.pop(from_index)
        self.tab_layout.removeWidget(btn)
        
        self.tab_buttons.insert(to_index, btn)
        self.tab_layout.insertWidget(to_index, btn)
        
        # Refresh indices
        self.refresh_indices()
        
        # Emit signal
        self.tab_moved.emit(from_index, to_index)
    
    def remove_tab_button(self, index):
        """Remove tab button with ripple effect"""
        if 0 <= index < len(self.tab_buttons):
            btn = self.tab_buttons[index]
            
            # Create ripple effect at button position
            btn_pos = btn.mapTo(self, btn.rect().center())
            self.ripples.append(RippleEffect(btn_pos.x(), btn_pos.y()))
            
            # Remove button
            self.tab_buttons.pop(index)
            self.tab_layout.removeWidget(btn)
            btn.deleteLater()
            
            # Update indices
            self.refresh_indices()
    
    def refresh_indices(self):
        """Update all tab button indices"""
        for i, btn in enumerate(self.tab_buttons):
            btn.tab_index = i
            btn.update()
    
    def set_active_tab(self, index):
        """Highlight active tab"""
        for i, btn in enumerate(self.tab_buttons):
            btn.setChecked(i == index)
    
    def update_tab_title(self, index, title):
        """Update tab title"""
        if 0 <= index < len(self.tab_buttons):
            self.tab_buttons[index].set_title(title)
    
    def paintEvent(self, event):
        """Draw fluid background"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Dark fluid background
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor(15, 30, 35))
        gradient.setColorAt(0.5, QColor(10, 25, 30))
        gradient.setColorAt(1, QColor(15, 30, 35))
        
        painter.fillRect(self.rect(), QBrush(gradient))
        
        # Draw fluid particles
        for particle in self.fluid_particles:
            gradient = QRadialGradient(particle.x, particle.y, particle.size * 2)
            alpha = int(particle.opacity * 100)
            gradient.setColorAt(0, QColor(100, 255, 200, alpha))
            gradient.setColorAt(1, QColor(100, 255, 200, 0))
            
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(particle.x, particle.y), 
                              particle.size * 2, particle.size * 2)
        
        # Draw ripple effects
        for ripple in self.ripples:
            alpha = int(ripple.opacity * 150)
            painter.setPen(QPen(QColor(100, 255, 200, alpha), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(ripple.x, ripple.y), ripple.radius, ripple.radius)
            
            # Inner ripple
            if ripple.radius > 20:
                painter.drawEllipse(QPointF(ripple.x, ripple.y), 
                                  ripple.radius - 20, ripple.radius - 20)
        
        painter.end()


class TabManager:
    """Manages browser tabs and their state"""
    
    def __init__(self, tab_stack: QStackedWidget, sidebar: TabSidebar):
        self.tab_stack = tab_stack
        self.sidebar = sidebar
        self.tabs = []
        self.current_index = 0
        
    def add_tab(self, browser_tab):
        """Add new tab to manager"""
        self.tabs.append(browser_tab)
        self.tab_stack.addWidget(browser_tab)
        self.sidebar.add_tab_button("New Tab")
        
        # Connect title updates
        browser_tab.titleChanged.connect(
            lambda title, tab=browser_tab: self._update_title(tab, title)
        )
        
        # Switch to new tab
        new_index = len(self.tabs) - 1
        self.switch_to_tab(new_index)
        
    def remove_tab(self, index):
        """Remove tab at index"""
        if 0 <= index < len(self.tabs) and len(self.tabs) > 1:
            tab = self.tabs.pop(index)
            self.tab_stack.removeWidget(tab)
            self.sidebar.remove_tab_button(index)
            tab.deleteLater()
            
            # Switch to nearby tab
            new_index = max(0, index - 1)
            self.current_index = new_index
            self.switch_to_tab(new_index)
            
            return True
        return False
    
    def switch_to_tab(self, index):
        """Switch to tab at index"""
        if 0 <= index < len(self.tabs):
            self.current_index = index
            self.tab_stack.setCurrentIndex(index)
            self.sidebar.set_active_tab(index)
    
    def next_tab(self):
        """Switch to next tab (circular)"""
        next_index = (self.current_index + 1) % len(self.tabs)
        self.switch_to_tab(next_index)
    
    def previous_tab(self):
        """Switch to previous tab (circular)"""
        prev_index = (self.current_index - 1) % len(self.tabs)
        self.switch_to_tab(prev_index)
    
    def get_current_tab(self):
        """Get currently active tab"""
        if self.tabs:
            return self.tabs[self.current_index]
        return None
    
    def tab_count(self):
        """Get number of tabs"""
        return len(self.tabs)
    
    def _update_title(self, tab, title):
        """Update tab title in sidebar"""
        try:
            index = self.tabs.index(tab)
            short_title = title[:30] if title else "New Tab"
            self.sidebar.update_tab_title(index, short_title)
        except (ValueError, IndexError):
            pass