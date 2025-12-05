"""
Download Manager
Handles file downloads with progress tracking and management
"""

import os
from pathlib import Path
from datetime import datetime
from PyQt6.QtCore import Qt, QObject, pyqtSignal, QTimer, QUrl
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QScrollArea, QFileDialog, QProgressBar)
from PyQt6.QtGui import QPainter, QColor, QBrush, QRadialGradient, QFont, QPen
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest
import json


class DownloadItem(QWidget):
    """Single download item with progress and controls"""
    
    cancelled = pyqtSignal(object)  # Download request
    opened = pyqtSignal(str)  # File path
    show_in_folder = pyqtSignal(str)  # File path
    
    def __init__(self, download_request, parent=None):
        super().__init__(parent)
        self.download = download_request
        self.file_path = ""
        self.is_completed = False
        self.is_cancelled = False
        
        self.setup_ui()
        self.connect_signals()
        
    def setup_ui(self):
        """Initialize download item UI"""
        self.setFixedHeight(80)
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)
        
        # Top row: filename and size
        top_layout = QHBoxLayout()
        
        self.filename_label = QLabel(self.download.downloadFileName())
        self.filename_label.setStyleSheet("""
            QLabel {
                color: #c8f0e0;
                font-size: 13px;
                font-weight: bold;
            }
        """)
        
        self.size_label = QLabel(self.format_size(0))
        self.size_label.setStyleSheet("""
            QLabel {
                color: #8ab8a8;
                font-size: 11px;
            }
        """)
        
        top_layout.addWidget(self.filename_label)
        top_layout.addStretch()
        top_layout.addWidget(self.size_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #6a9fb5;
                border-radius: 8px;
                background-color: #1a1a1a;
                text-align: center;
                color: #c8f0e0;
                font-size: 10px;
                height: 20px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                           stop:0 #4a9fb5, stop:1 #6adfb5);
                border-radius: 6px;
            }
        """)
        
        # Bottom row: status and controls
        bottom_layout = QHBoxLayout()
        
        self.status_label = QLabel("Starting download...")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #8ab8a8;
                font-size: 10px;
            }
        """)
        
        # Control buttons
        self.pause_btn = QPushButton("⏸")
        self.pause_btn.setFixedSize(25, 25)
        self.pause_btn.setVisible(False)  # Not implemented yet
        
        self.cancel_btn = QPushButton("✕")
        self.cancel_btn.setFixedSize(25, 25)
        self.cancel_btn.clicked.connect(self.cancel_download)
        
        self.open_btn = QPushButton("📂")
        self.open_btn.setFixedSize(25, 25)
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self.open_file)
        
        self.folder_btn = QPushButton("📁")
        self.folder_btn.setFixedSize(25, 25)
        self.folder_btn.setVisible(False)
        self.folder_btn.clicked.connect(self.show_folder)
        
        for btn in [self.pause_btn, self.cancel_btn, self.open_btn, self.folder_btn]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #2a4a4a;
                    border: 1px solid #6a9fb5;
                    border-radius: 12px;
                    color: #c8f0e0;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #3a5a5a;
                    border: 2px solid #8adfb5;
                }
            """)
        
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.pause_btn)
        bottom_layout.addWidget(self.cancel_btn)
        bottom_layout.addWidget(self.open_btn)
        bottom_layout.addWidget(self.folder_btn)
        
        # Add all to main layout
        layout.addLayout(top_layout)
        layout.addWidget(self.progress_bar)
        layout.addLayout(bottom_layout)
        
        self.setLayout(layout)
        
        # Style the item
        self.setStyleSheet("""
            QWidget {
                background-color: #1a2a2a;
                border: 1px solid #3a5a5a;
                border-radius: 10px;
            }
        """)
        
    def connect_signals(self):
        """Connect download signals"""
        self.download.receivedBytesChanged.connect(self.update_progress)
        self.download.isFinishedChanged.connect(self.download_finished)
        self.download.stateChanged.connect(self.state_changed)
        
    def update_progress(self):
        """Update download progress"""
        received = self.download.receivedBytes()
        total = self.download.totalBytes()
        
        if total > 0:
            progress = int((received / total) * 100)
            self.progress_bar.setValue(progress)
            
            # Update size label
            size_text = f"{self.format_size(received)} / {self.format_size(total)}"
            self.size_label.setText(size_text)
            
            # Update status
            speed = self.calculate_speed(received)
            self.status_label.setText(f"Downloading... {speed}")
        
    def calculate_speed(self, bytes_received):
        """Calculate download speed (simplified)"""
        # This is a simple implementation, you might want to track time for accurate speed
        return f"{self.format_size(bytes_received)}/s"
    
    def download_finished(self):
        """Handle download completion"""
        if self.download.isFinished():
            if self.download.state() == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
                self.is_completed = True
                self.file_path = self.download.downloadDirectory() + "/" + self.download.downloadFileName()
                
                self.progress_bar.setValue(100)
                self.status_label.setText("✓ Download completed")
                self.status_label.setStyleSheet("QLabel { color: #6adfb5; font-size: 10px; font-weight: bold; }")
                
                # Show open/folder buttons
                self.cancel_btn.setVisible(False)
                self.open_btn.setVisible(True)
                self.folder_btn.setVisible(True)
            else:
                self.status_label.setText("✗ Download failed")
                self.status_label.setStyleSheet("QLabel { color: #ff6a6a; font-size: 10px; }")
    
    def state_changed(self, state):
        """Handle download state changes"""
        if state == QWebEngineDownloadRequest.DownloadState.DownloadCancelled:
            self.is_cancelled = True
            self.status_label.setText("✗ Download cancelled")
            self.status_label.setStyleSheet("QLabel { color: #ff8a6a; font-size: 10px; }")
            self.cancel_btn.setVisible(False)
    
    def cancel_download(self):
        """Cancel the download"""
        self.download.cancel()
        self.cancelled.emit(self.download)
    
    def open_file(self):
        """Open downloaded file"""
        if self.file_path and os.path.exists(self.file_path):
            self.opened.emit(self.file_path)
    
    def show_folder(self):
        """Show file in folder"""
        if self.file_path:
            self.show_in_folder.emit(os.path.dirname(self.file_path))
    
    @staticmethod
    def format_size(bytes_size):
        """Format bytes to human readable size"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f} TB"


class DownloadManagerWidget(QWidget):
    """Download manager main widget with bio-luminescent theme"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.download_items = []
        self.default_download_path = str(Path.home() / "Downloads")
        self.setup_ui()
        
    def setup_ui(self):
        """Initialize download manager UI"""
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle("Download Manager")
        self.setGeometry(100, 100, 700, 500)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header = QWidget()
        header.setFixedHeight(60)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(20, 10, 20, 10)
        
        title = QLabel("📥 Download Manager")
        title.setStyleSheet("""
            QLabel {
                color: #6adfb5;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        
        self.path_btn = QPushButton("📁 Change Download Location")
        self.path_btn.clicked.connect(self.change_download_path)
        self.path_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a4a4a;
                border: 2px solid #6a9fb5;
                border-radius: 8px;
                color: #c8f0e0;
                padding: 8px 15px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #3a5a5a;
                border: 2px solid #8adfb5;
            }
        """)
        
        self.clear_btn = QPushButton("🗑 Clear Completed")
        self.clear_btn.clicked.connect(self.clear_completed)
        self.clear_btn.setStyleSheet(self.path_btn.styleSheet())
        
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(self.path_btn)
        header_layout.addWidget(self.clear_btn)
        header.setLayout(header_layout)
        
        # Download path display
        path_widget = QWidget()
        path_widget.setFixedHeight(35)
        path_layout = QHBoxLayout()
        path_layout.setContentsMargins(20, 5, 20, 5)
        
        path_label = QLabel(f"Save to: {self.default_download_path}")
        path_label.setStyleSheet("""
            QLabel {
                color: #8ab8a8;
                font-size: 11px;
            }
        """)
        path_layout.addWidget(path_label)
        path_widget.setLayout(path_layout)
        self.path_label = path_label
        
        # Scroll area for downloads
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #0a1a1a;
            }
        """)
        
        self.download_container = QWidget()
        self.download_layout = QVBoxLayout()
        self.download_layout.setContentsMargins(10, 10, 10, 10)
        self.download_layout.setSpacing(10)
        self.download_layout.addStretch()
        self.download_container.setLayout(self.download_layout)
        
        scroll.setWidget(self.download_container)
        
        # Empty state
        self.empty_label = QLabel("No downloads yet\nDownloads will appear here")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("""
            QLabel {
                color: #6a8a8a;
                font-size: 14px;
                padding: 50px;
            }
        """)
        
        layout.addWidget(header)
        layout.addWidget(path_widget)
        layout.addWidget(self.empty_label)
        layout.addWidget(scroll)
        
        self.setLayout(layout)
        
        # Style window
        self.setStyleSheet("""
            QWidget {
                background-color: #0a1a1a;
            }
        """)
        
    def add_download(self, download_request):
        """Add a new download to the manager"""
        # Hide empty label
        if self.empty_label.isVisible():
            self.empty_label.hide()
        
        # Set download path
        download_path = self.default_download_path + "/" + download_request.downloadFileName()
        download_request.setDownloadDirectory(self.default_download_path)
        
        # Create download item
        item = DownloadItem(download_request)
        item.cancelled.connect(lambda: print("Download cancelled"))
        item.opened.connect(self.open_file)
        item.show_in_folder.connect(self.open_folder)
        
        # Add to layout (before stretch)
        self.download_layout.insertWidget(self.download_layout.count() - 1, item)
        self.download_items.append(item)
        
        # Accept and start download
        download_request.accept()
        
        # Show window if hidden
        if not self.isVisible():
            self.show()
            self.raise_()
    
    def change_download_path(self):
        """Change default download location"""
        path = QFileDialog.getExistingDirectory(
            self,
            "Select Download Location",
            self.default_download_path
        )
        
        if path:
            self.default_download_path = path
            self.path_label.setText(f"Save to: {path}")
    
    def clear_completed(self):
        """Clear completed downloads from list"""
        items_to_remove = []
        
        for item in self.download_items:
            if item.is_completed or item.is_cancelled:
                items_to_remove.append(item)
        
        for item in items_to_remove:
            self.download_layout.removeWidget(item)
            self.download_items.remove(item)
            item.deleteLater()
        
        # Show empty label if no downloads
        if len(self.download_items) == 0:
            self.empty_label.show()
    
    def open_file(self, file_path):
        """Open file with default application"""
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
    
    def open_folder(self, folder_path):
        """Open folder in file manager"""
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder_path))
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts"""
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        elif event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_W:
                self.hide()
        super().keyPressEvent(event)


class DownloadManager(QObject):
    """
    Download Manager Controller
    Manages downloads and integrates with browser
    """
    
    download_started = pyqtSignal(str)  # filename
    download_completed = pyqtSignal(str)  # file_path
    
    def __init__(self, profile):
        super().__init__()
        self.profile = profile
        self.widget = DownloadManagerWidget()
        
        # Connect profile download signal
        self.profile.downloadRequested.connect(self.handle_download)
        
        # Load settings
        self.load_settings()
    
    def handle_download(self, download_request):
        """Handle new download request"""
        filename = download_request.downloadFileName()
        print(f"📥 Download requested: {filename}")
        
        self.download_started.emit(filename)
        self.widget.add_download(download_request)
    
    def show_download_manager(self):
        """Show download manager window"""
        self.widget.show()
        self.widget.raise_()
        self.widget.activateWindow()
    
    def load_settings(self):
        """Load download manager settings"""
        # Load from config if exists
        config_dir = Path.home() / ".config" / "minimal-browser"
        settings_file = config_dir / "download_settings.json"
        
        if settings_file.exists():
            try:
                with open(settings_file, 'r') as f:
                    settings = json.load(f)
                    self.widget.default_download_path = settings.get(
                        'download_path',
                        self.widget.default_download_path
                    )
            except Exception as e:
                print(f"Failed to load download settings: {e}")
    
    def save_settings(self):
        """Save download manager settings"""
        config_dir = Path.home() / ".config" / "minimal-browser"
        config_dir.mkdir(parents=True, exist_ok=True)
        settings_file = config_dir / "download_settings.json"
        
        settings = {
            'download_path': self.widget.default_download_path
        }
        
        try:
            with open(settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
        except Exception as e:
            print(f"Failed to save download settings: {e}")


# Integration instructions for main.py:
"""
1. Import in main.py:
   from download_manager import DownloadManager

2. In MinimalBrowser.__init__():
   self.download_manager = DownloadManager(self.session_manager.get_profile())

3. Add keyboard shortcut in setup_shortcuts():
   QShortcut(QKeySequence("Ctrl+J"), self, self.download_manager.show_download_manager)

4. Optional: Connect signals for notifications
   self.download_manager.download_started.connect(lambda f: print(f"Download started: {f}"))
   self.download_manager.download_completed.connect(lambda f: print(f"Download completed: {f}"))
"""