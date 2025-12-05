"""
Private/Incognito Mode
Separate browsing profile with no history, cookies, or cache persistence
"""

from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QMessageBox)
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
from PyQt6.QtGui import QColor, QPainter, QLinearGradient, QFont
from browser_tab import BrowserTab


class PrivateIndicatorWidget(QWidget):
    """Visual indicator for private browsing mode"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize indicator UI"""
        layout = QHBoxLayout()
        layout.setContentsMargins(15, 5, 15, 5)
        
        # Icon and text
        icon_label = QLabel("🕶️")
        icon_label.setStyleSheet("font-size: 18px;")
        
        text_label = QLabel("Private Browsing Mode")
        text_label.setStyleSheet("""
            QLabel {
                color: #bb86fc;
                font-size: 13px;
                font-weight: bold;
            }
        """)
        
        info_label = QLabel("Your browsing is private. No history, cookies, or cache saved.")
        info_label.setStyleSheet("""
            QLabel {
                color: #d4a4ff;
                font-size: 11px;
            }
        """)
        
        # Close button
        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(25, 25)
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a2a4a;
                border: 1px solid #8a5a8a;
                border-radius: 12px;
                color: #d4a4ff;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #6a3a6a;
                border: 2px solid #bb86fc;
            }
        """)
        
        # Add to layout
        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        layout.addWidget(info_label)
        layout.addStretch()
        layout.addWidget(self.close_btn)
        
        self.setLayout(layout)
        
        # Style with purple gradient
        self.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                           stop:0 #2a1a3a, stop:1 #3a2a4a);
                border-bottom: 2px solid #8a5a8a;
            }
        """)


class PrivateBrowserTab(BrowserTab):
    """Browser tab with private profile"""
    loading_started = pyqtSignal()
    loading_finished = pyqtSignal()
    new_tab_requested = pyqtSignal(str)
    
    def __init__(self, url=None, private_profile=None):
        # Don't call super().__init__() yet, we need to setup profile first
        QWidget.__init__(self)  # Call QWidget init instead
        
        # Use private profile
        if private_profile:
            page = QWebEnginePage(private_profile, self)
            self.setPage(page)
            
            # Connect popup handler
            page.newWindowRequested.connect(self.handle_new_window)
        
        # Connect loading signals
        
        self.loadStarted.connect(self.on_load_started)
        self.loadFinished.connect(self.on_load_finished)
        
        if url:
            self.navigate_to(url)
        else:
            from config import DEFAULT_URL
            self.setUrl(QUrl(DEFAULT_URL))
    
    def handle_new_window(self, request):
        """Handle popup windows in private mode"""
        url = request.requestedUrl().toString()
        print(f"🕶️ Private popup requested: {url}")
        
        # Open in new private tab
        self.new_tab_requested.emit(url)
        request.openIn(self.page())
    
    def on_load_started(self):
        """Called when page starts loading"""
        self.loading_started.emit()
    
    def on_load_finished(self, success):
        """Called when page finishes loading"""
        self.loading_finished.emit()


class PrivateBrowsingManager:
    """
    Private Browsing Mode Manager
    Manages private browsing sessions with separate profile
    """
    
    def __init__(self):
        self.private_profile = None
        self.is_private_mode_active = False
        self.private_tabs = []  # Track private tabs
        self.indicator_widget = None
        self.setup_private_profile()
    
    def setup_private_profile(self):
        """Create off-the-record (private) profile"""
        # Create an off-the-record profile (in-memory only)
        self.private_profile = QWebEngineProfile()
        
        # Configure private settings
        settings = self.private_profile.settings()
        
        # Enable necessary features
        settings.setAttribute(settings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(settings.WebAttribute.JavascriptCanOpenWindows, True)
        settings.setAttribute(settings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(settings.WebAttribute.AllowWindowActivationFromJavaScript, True)
        
        # Disable persistent storage
        self.private_profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies
        )
        
        # Use memory cache only
        self.private_profile.setHttpCacheType(
            QWebEngineProfile.HttpCacheType.MemoryHttpCache
        )
        
        # No cache path (memory only)
        self.private_profile.setCachePath("")
        self.private_profile.setPersistentStoragePath("")
        
        print("🕶️ Private profile created (off-the-record)")
    
    def create_private_tab(self, url=None):
        """Create a new private browsing tab"""
        if not self.is_private_mode_active:
            self.is_private_mode_active = True
        
        # Create tab with private profile
        private_tab = PrivateBrowserTab(url, self.private_profile)
        
        # Track private tabs
        self.private_tabs.append(private_tab)
        
        print(f"🕶️ Private tab created (total: {len(self.private_tabs)})")
        
        return private_tab
    
    def close_private_tab(self, tab):
        """Close a private tab"""
        if tab in self.private_tabs:
            self.private_tabs.remove(tab)
            
            # If no more private tabs, deactivate private mode
            if len(self.private_tabs) == 0:
                self.is_private_mode_active = False
                self.clear_private_data()
                print("🕶️ All private tabs closed. Private data cleared.")
    
    def get_indicator_widget(self, parent=None):
        """Get or create indicator widget"""
        if not self.indicator_widget:
            self.indicator_widget = PrivateIndicatorWidget(parent)
        return self.indicator_widget
    
    def is_private_tab(self, tab):
        """Check if tab is in private mode"""
        return tab in self.private_tabs
    
    def clear_private_data(self):
        """Clear all private browsing data"""
        if self.private_profile:
            # Clear cookies
            self.private_profile.cookieStore().deleteAllCookies()
            
            # Clear cache
            self.private_profile.clearHttpCache()
            
            print("🕶️ Private browsing data cleared")
    
    def close_all_private_tabs(self):
        """Close all private tabs"""
        count = len(self.private_tabs)
        self.private_tabs.clear()
        self.is_private_mode_active = False
        self.clear_private_data()
        
        print(f"🕶️ Closed {count} private tabs and cleared data")
        
        return count
    
    def show_private_mode_info(self, parent=None):
        """Show information about private mode"""
        msg = QMessageBox(parent)
        msg.setWindowTitle("Private Browsing Mode")
        msg.setIcon(QMessageBox.Icon.Information)
        
        text = """
<h2 style='color: #bb86fc;'>🕶️ Private Browsing Mode</h2>

<p><b>What's Private:</b></p>
<ul>
<li>✓ No browsing history saved</li>
<li>✓ No cookies saved after closing tabs</li>
<li>✓ No cache files written to disk</li>
<li>✓ No form data or search history saved</li>
<li>✓ Separate session from normal tabs</li>
</ul>

<p><b>What's NOT Private:</b></p>
<ul>
<li>✗ Your ISP can still see your activity</li>
<li>✗ Websites you visit know your IP address</li>
<li>✗ Downloads are still saved to disk</li>
<li>✗ Bookmarks you create are saved</li>
</ul>

<p><b>Tips:</b></p>
<ul>
<li>Use Ctrl+Shift+N to open private tabs</li>
<li>Private tabs have a purple theme</li>
<li>Close all private tabs to clear data</li>
<li>Consider using a VPN for true privacy</li>
</ul>
        """
        
        msg.setText(text)
        msg.setStyleSheet("""
            QMessageBox {
                background-color: #1a1a1a;
            }
            QLabel {
                color: #d4d4d4;
            }
        """)
        
        msg.exec()


class PrivateTabManager:
    """
    Enhanced tab manager with private mode support
    Integrates with main browser
    """
    
    def __init__(self, main_browser):
        self.browser = main_browser
        self.private_manager = PrivateBrowsingManager()
        self.indicator = None
    
    def create_private_tab(self, url=None):
        """Create and add private tab to browser"""
        # Create private tab
        private_tab = self.private_manager.create_private_tab(url)
        
        # Add to browser's tab manager
        self.browser.tab_manager.add_tab(private_tab)
        
        # Show indicator if not visible
        self.show_private_indicator()
        
        # Connect close signal
        private_tab.destroyed.connect(
            lambda: self.private_manager.close_private_tab(private_tab)
        )
        
        # Update tab appearance
        self.update_private_tab_appearance()
        
        return private_tab
    
    def show_private_indicator(self):
        """Show private mode indicator banner"""
        if not self.indicator:
            self.indicator = self.private_manager.get_indicator_widget(
                self.browser
            )
            
            # Insert at top of layout
            main_layout = self.browser.centralWidget().layout()
            main_layout.insertWidget(0, self.indicator)
            
            # Connect close button
            self.indicator.close_btn.clicked.connect(self.close_all_private_tabs)
        
        self.indicator.show()
    
    def hide_private_indicator(self):
        """Hide private mode indicator"""
        if self.indicator:
            self.indicator.hide()
    
    def update_private_tab_appearance(self):
        """Update sidebar to show private tabs differently"""
        # Update sidebar theme for private tabs
        if hasattr(self.browser, 'sidebar'):
            # Add purple tint to sidebar when private mode active
            if self.private_manager.is_private_mode_active:
                self.browser.sidebar.setStyleSheet("""
                    QWidget {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                                   stop:0 #1a0a2a, stop:1 #0a1a1a);
                    }
                """)
    
    def is_private_tab(self, tab):
        """Check if tab is private"""
        return self.private_manager.is_private_tab(tab)
    
    def close_all_private_tabs(self):
        """Close all private tabs and clear data"""
        reply = QMessageBox.question(
            self.browser,
            "Close Private Tabs",
            "Close all private tabs and clear browsing data?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Get list of private tabs
            private_tabs = self.private_manager.private_tabs.copy()
            
            # Close each tab
            for tab in private_tabs:
                # Find tab index
                try:
                    index = self.browser.tab_manager.tabs.index(tab)
                    self.browser.close_tab_by_index(index)
                except ValueError:
                    pass
            
            # Hide indicator
            self.hide_private_indicator()
            
            # Reset sidebar appearance
            if hasattr(self.browser, 'sidebar'):
                self.browser.sidebar.setStyleSheet("")
            
            print("🕶️ All private tabs closed")
    
    def show_private_info(self):
        """Show private mode information"""
        self.private_manager.show_private_mode_info(self.browser)


# Integration instructions for main.py:
"""
1. Import in main.py:
   from private_mode import PrivateTabManager

2. In MinimalBrowser.__init__():
   # After creating tab_manager
   self.private_tab_manager = PrivateTabManager(self)

3. Add method to MinimalBrowser:
   def new_private_tab(self, url=None):
       '''Open new private browsing tab'''
       self.private_tab_manager.create_private_tab(url)

4. Add keyboard shortcut in setup_shortcuts():
   QShortcut(QKeySequence("Ctrl+Shift+N"), self, self.new_private_tab)

5. Add to sidebar or menu:
   # In sidebar or header
   private_btn = QPushButton("🕶️ Private")
   private_btn.clicked.connect(self.new_private_tab)

6. Optional: Show info button
   info_btn = QPushButton("ℹ️ About Private Mode")
   info_btn.clicked.connect(self.private_tab_manager.show_private_info)

7. Update close_tab_by_index to handle private tabs:
   def close_tab_by_index(self, index):
       if 0 <= index < self.tab_manager.tab_count():
           tab = self.tab_manager.tabs[index]
           
           # Check if private tab
           if self.private_tab_manager.is_private_tab(tab):
               self.private_tab_manager.private_manager.close_private_tab(tab)
           
           # Rest of close logic...

8. Update config.py with new shortcut:
   SHORTCUTS = {
       # ... existing shortcuts
       'private_tab': 'Ctrl+Shift+N',
   }
"""