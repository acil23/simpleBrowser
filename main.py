#!/usr/bin/env python3
"""
Minimalist Keyboard-Driven Browser
Main entry point

Designed for Hyprland on Manjaro Linux
"""

import sys
import os
from pathlib import Path
import json



# Suppress Qt warnings
os.environ['QT_LOGGING_RULES'] = '*.debug=false;qt.qpa.*=false'
os.environ['QTWEBENGINE_CHROMIUM_FLAGS'] = '--disable-logging --log-level=3'

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, 
                             QHBoxLayout, QStackedWidget, QMenu)
from PyQt6.QtGui import QKeySequence, QShortcut

from config import SHORTCUTS, DEFAULT_URL, SIDEBAR_VISIBLE_DEFAULT
from browser_tab import BrowserTab
from tab_manager import TabManager, TabSidebar
from search_overlay import SearchOverlay
from loading_indicator import KuchiyoseLoadingIndicator
from session_manager import SessionManager
# Add these imports at the top of main.py
from download_manager import DownloadManager
from history_manager import HistoryManager
from bookmark_manager import BookmarkManagerWidget
from devtools_integration import DevToolsManager
from private_mode import PrivateTabManager
from enhanced_search import EnhancedSearchBar, SearchEngineManager
from enhanced_tabs import (EnhancedTabManager, TabGroupDialog,
                           TabPreviewWidget, TabSuspendManager)


class MinimalBrowser(QMainWindow):
    """Main browser window with keyboard-driven interface"""
    
    def __init__(self):
        super().__init__()
        self.sidebar_visible = SIDEBAR_VISIBLE_DEFAULT
        
        # Session manager for persistent storage
        self.session_manager = SessionManager()

        # ✅ NEW: Initialize all managers
        config_dir = Path.home() / ".config" / "minimal-browser"

        # 1. Download Manager
        self.download_manager = DownloadManager(
            self.session_manager.get_profile()
        )

        # 2. History Manager
        self.history_manager = HistoryManager(config_dir)
        self.history_manager.widget.open_url.connect(self.add_new_tab)
        
        # 3. Bookmark Manager
        bookmarks_file = config_dir / "bookmarks.json"
        self.bookmark_manager = BookmarkManagerWidget(str(bookmarks_file))
        self.bookmark_manager.open_url.connect(self.add_new_tab)
        
        # 4. DevTools Manager (initialized in init_ui)
        self.devtools_manager = None
        
        # 5. Private Mode Manager (initialized after tab_manager)
        self.private_tab_manager = None
        
        # Bookmarks (keep for backward compatibility)
        self.bookmarks = self.session_manager.load_bookmarks()
        self.recently_closed = []
        
        # # Bookmarks
        # self.bookmarks = self.session_manager.load_bookmarks()
        # self.recently_closed = []  # Stack of recently closed tabs
        
        self.init_ui()

        # [BARU] Setup Enhanced Tab Manager (SETELAH init_ui karena butuh self.tab_manager)
        self.enhanced_tab_manager = EnhancedTabManager(self.tab_manager, config_dir)
        
        # [BARU] Hubungkan sinyal context menu dari sidebar
        self.sidebar.context_menu_requested.connect(self.show_tab_context_menu)

        self.setup_shortcuts()
        
        # Restore previous session or add first tab
        self.restore_session()
        # [BARU] Hubungkan sinyal open_url dari history & bookmark manager
        self.history_manager.widget.open_url.connect(self.add_new_tab)
        self.bookmark_manager.open_url.connect(self.add_new_tab)
        
    def init_ui(self):
        """Initialize main UI"""
        self.setWindowTitle("Minimal Browser")
        self.setGeometry(100, 100, 1200, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = TabSidebar()
        self.sidebar.hide()
        
        # ✅ NEW: Setup DevTools with splitter
        self.tab_stack = QStackedWidget()
        self.devtools_manager = DevToolsManager(central_widget)
        devtools_splitter = self.devtools_manager.setup_devtools(
            main_layout, 
            self.tab_stack
        )
        
        # Tab manager
        self.tab_manager = TabManager(self.tab_stack, self.sidebar)
        
        # ✅ NEW: Initialize Private Tab Manager
        self.private_tab_manager = PrivateTabManager(self)
        
        # Connect sidebar signals
        self.sidebar.tab_selected.connect(self.tab_manager.switch_to_tab)
        self.sidebar.tab_moved.connect(self.handle_tab_moved)
        self.sidebar.tab_closed.connect(self.close_tab_by_index)
        self.sidebar.home_clicked.connect(self.go_home)
        self.sidebar.back_clicked.connect(self.go_back)
        self.sidebar.forward_clicked.connect(self.go_forward)
        self.sidebar.new_tab_clicked.connect(self.new_tab)
        
        # Add to layout (use splitter instead of tab_stack)
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(devtools_splitter)  # ✅ CHANGED
        
        central_widget.setLayout(main_layout)
        
        # Search overlay
        self.search_overlay = SearchOverlay(
            self.history_manager, 
            self.bookmark_manager, 
            central_widget
        )
        self.search_overlay.search_submitted.connect(self.handle_search)
        self.search_overlay.url_edited.connect(self.handle_url_edit)
        self.search_overlay.setGeometry(0, 0, self.width(), self.height())
        
        # Loading indicator
        self.loading_indicator = KuchiyoseLoadingIndicator(central_widget)
        self.loading_indicator.setGeometry(0, 0, self.width(), self.height())
        
    def setup_shortcuts(self):
        """Setup all keyboard shortcuts"""
        # Navigation
        QShortcut(QKeySequence(SHORTCUTS['back']), self, self.go_back)
        QShortcut(QKeySequence(SHORTCUTS['forward']), self, self.go_forward)
        
        # Tab management
        QShortcut(QKeySequence(SHORTCUTS['new_tab']), self, self.new_tab)
        QShortcut(QKeySequence(SHORTCUTS['close_tab']), self, self.close_current_tab)
        QShortcut(QKeySequence(SHORTCUTS['next_tab']), self, self.tab_manager.next_tab)
        QShortcut(QKeySequence(SHORTCUTS['previous_tab']), self, self.tab_manager.previous_tab)
        QShortcut(QKeySequence(SHORTCUTS['toggle_sidebar']), self, self.toggle_sidebar)
        
        # Search and URL
        QShortcut(QKeySequence(SHORTCUTS['search']), self, self.show_search)
        QShortcut(QKeySequence(SHORTCUTS['edit_url']), self, self.edit_url)
        
        # ✅ NEW: Download Manager
        QShortcut(QKeySequence("Ctrl+J"), self, self.show_downloads)
        
        # ✅ NEW: History Manager
        QShortcut(QKeySequence("Ctrl+H"), self, self.show_history)
        
        # ✅ NEW: Enhanced Bookmarks
        QShortcut(QKeySequence("Ctrl+B"), self, self.show_bookmarks)
        QShortcut(QKeySequence("Ctrl+D"), self, self.bookmark_current_page)
        
        # ✅ NEW: Developer Tools
        QShortcut(QKeySequence("F12"), self, self.toggle_devtools)
        QShortcut(QKeySequence("Ctrl+Shift+I"), self, self.toggle_devtools)
        
        # ✅ NEW: Private Mode
        QShortcut(QKeySequence("Ctrl+Shift+N"), self, self.new_private_tab)
        
        # Other features (keep existing)
        QShortcut(QKeySequence("Ctrl+Shift+D"), self, self.duplicate_tab)
        QShortcut(QKeySequence("Ctrl+Shift+T"), self, self.reopen_closed_tab)
        QShortcut(QKeySequence("Ctrl+F"), self, self.find_in_page)
        QShortcut(QKeySequence("Ctrl++"), self, self.zoom_in)
        QShortcut(QKeySequence("Ctrl+-"), self, self.zoom_out)
        QShortcut(QKeySequence("Ctrl+0"), self, self.reset_zoom)
        QShortcut(QKeySequence("F11"), self, self.toggle_fullscreen)
        QShortcut(QKeySequence("Ctrl+R"), self, self.reload_page)

        QShortcut(QKeySequence("Ctrl+Shift+P"), self, self.toggle_pin_tab)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self, self.toggle_suspend_tab)
        QShortcut(QKeySequence("Ctrl+Shift+G"), self, self.create_tab_group_dialog)
        
        # Direct tab access
        for i in range(1, 10):
            QShortcut(QKeySequence(SHORTCUTS[f'tab_{i}']), self, 
                    lambda idx=i-1: self.tab_manager.switch_to_tab(idx))
    
    # ========== Tab Management ==========
    
    def add_new_tab(self, url=None):
        """Add new browser tab"""
        profile = self.session_manager.get_profile()
        browser_tab = BrowserTab(url or DEFAULT_URL, profile=profile)
        
        # Connect loading signals
        browser_tab.loading_started.connect(self.loading_indicator.start_loading)
        browser_tab.loading_finished.connect(self.loading_indicator.stop_loading)
        
        # Connect popup handler
        browser_tab.new_tab_requested.connect(self.add_new_tab)
        
        # Connect History & DevTools
        browser_tab.urlChanged.connect(
            lambda url: self.history_manager.add_visit(
                url.toString(), 
                browser_tab.title()
            )
        )
        browser_tab.loadFinished.connect(
            lambda: self.devtools_manager.set_current_page(browser_tab.page())
        )
        
        # [PERBAIKAN UTAMA ADALAH DI SINI]
        # JANGAN gunakan: self.tab_manager.add_tab(browser_tab)
        # TAPI gunakan:
        if hasattr(self, 'enhanced_tab_manager'):
            self.enhanced_tab_manager.add_tab(browser_tab)
        else:
            # Fallback jika dipanggil sebelum enhanced manager siap (jarang terjadi jika urutan init benar)
            self.tab_manager.add_tab(browser_tab)
            
        return browser_tab
    
    # ==========================================
    # [BARU] LOGIKA ENHANCED TABS
    # ==========================================

    def toggle_pin_tab(self):
        """Pin/Unpin current tab"""
        idx = self.tab_manager.current_index
        if self.enhanced_tab_manager.is_pinned(idx):
            self.enhanced_tab_manager.unpin_tab(idx)
            self.sidebar.update_tab_status(idx, is_pinned=False)
        else:
            self.enhanced_tab_manager.pin_tab(idx)
            self.sidebar.update_tab_status(idx, is_pinned=True)

    def toggle_suspend_tab(self):
        """Suspend/Resume current tab"""
        idx = self.tab_manager.current_index
        if self.enhanced_tab_manager.is_suspended(idx):
            self.enhanced_tab_manager.resume_tab(idx)
            self.sidebar.update_tab_status(idx, is_suspended=False)
        else:
            self.enhanced_tab_manager.suspend_tab(idx)
            self.sidebar.update_tab_status(idx, is_suspended=True)

    def create_tab_group_dialog(self):
        """Show dialog to create group"""
        dialog = TabGroupDialog(parent=self)
        if dialog.exec():
            data = dialog.get_group_data()
            # Buat grup dengan tab saat ini
            current_idx = self.tab_manager.current_index
            self.enhanced_tab_manager.create_group(data['name'], data['color'], [current_idx])
            print(f"Group created: {data['name']}")

    def show_tab_context_menu(self, index, global_pos):
        """Show context menu for tabs on sidebar"""
        menu = QMenu(self)
        
        # Actions
        pin_action = QAction("📌 Unpin Tab" if self.enhanced_tab_manager.is_pinned(index) else "📌 Pin Tab", self)
        pin_action.triggered.connect(lambda: self.toggle_pin_status(index))
        
        suspend_action = QAction("▶️ Resume Tab" if self.enhanced_tab_manager.is_suspended(index) else "💤 Suspend Tab", self)
        suspend_action.triggered.connect(lambda: self.toggle_suspend_status(index))
        
        group_action = QAction("📁 Add to New Group", self)
        group_action.triggered.connect(self.create_tab_group_dialog)
        
        close_action = QAction("❌ Close Tab", self)
        close_action.triggered.connect(lambda: self.close_tab_by_index(index))

        menu.addAction(pin_action)
        menu.addAction(suspend_action)
        menu.addSeparator()
        menu.addAction(group_action)
        menu.addSeparator()
        menu.addAction(close_action)
        
        menu.exec(global_pos)

    # Helper untuk context menu (karena toggle_pin_tab di atas pakai current_index)
    def toggle_pin_status(self, index):
        if self.enhanced_tab_manager.is_pinned(index):
            self.enhanced_tab_manager.unpin_tab(index)
            self.sidebar.update_tab_status(index, is_pinned=False)
        else:
            self.enhanced_tab_manager.pin_tab(index)
            self.sidebar.update_tab_status(index, is_pinned=True)

    def toggle_suspend_status(self, index):
        if self.enhanced_tab_manager.is_suspended(index):
            self.enhanced_tab_manager.resume_tab(index)
            self.sidebar.update_tab_status(index, is_suspended=False)
        else:
            self.enhanced_tab_manager.suspend_tab(index)
            self.sidebar.update_tab_status(index, is_suspended=True)
    
    def close_current_tab(self):
        """Close currently active tab"""
        self.close_tab_by_index(self.tab_manager.current_index)
    
    def close_tab_by_index(self, index):
        """Close tab at specific index"""
        if self.tab_manager.tab_count() > 1:
            # Save to recently closed
            if 0 <= index < self.tab_manager.tab_count():
                tab = self.tab_manager.tabs[index]
                
                # ✅ NEW: Check if private tab
                if self.private_tab_manager.is_private_tab(tab):
                    self.private_tab_manager.private_manager.close_private_tab(tab)
                
                self.recently_closed.append({
                    'url': tab.get_url(),
                    'title': tab.get_title()
                })
                self.recently_closed = self.recently_closed[-10:]
            
            self.tab_manager.remove_tab(index)
        else:
            self.save_and_close()
    
    def new_tab(self):
        """Open new tab with default URL"""
        self.add_new_tab(DEFAULT_URL)
    
    def handle_tab_moved(self, from_index, to_index):
        """Handle tab reordering"""
        # Move the actual tab widget
        if 0 <= from_index < self.tab_manager.tab_count() and 0 <= to_index < self.tab_manager.tab_count():
            # Swap in tabs list
            tabs = self.tab_manager.tabs
            tabs[from_index], tabs[to_index] = tabs[to_index], tabs[from_index]
            
            # Update current index if needed
            if self.tab_manager.current_index == from_index:
                self.tab_manager.current_index = to_index
            elif self.tab_manager.current_index == to_index:
                self.tab_manager.current_index = from_index
    
    # ========== Sidebar ==========
    
    def toggle_sidebar(self):
        """Toggle sidebar visibility"""
        if self.sidebar_visible:
            self.sidebar.hide()
            self.sidebar_visible = False
        else:
            self.sidebar.show()
            self.sidebar_visible = True
    
    # ========== Navigation ==========
    
    def go_home(self):
        """Navigate to home page (Google) in current tab"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_tab.navigate_to(DEFAULT_URL)
    
    def go_back(self):
        """Navigate back in current tab"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_tab.back()
    
    def go_forward(self):
        """Navigate forward in current tab"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_tab.forward()

    def handle_video_fullscreen(self, enter_fullscreen):
        if enter_fullscreen:
            # Hide UI elements
            if self.sidebar_visible:
                self.sidebar.hide()
            
            # Enter fullscreen
            self.showFullScreen()
        else:
            # Exit fullscreen
            self.showNormal()
            
            # Restore UI
            if self.sidebar_visible:
                self.sidebar.show()

    def keyPressEvent(self, event):
        # ESC exits video fullscreen
        if event.key() == Qt.Key.Key_Escape and self.is_video_fullscreen:
            current_tab.triggerPageAction(
                current_tab.page().WebAction.ExitFullScreen
            )
    
    # ========== Search & URL ==========
    
    def show_search(self):
        """Show search overlay for NEW tab"""
        self.search_overlay.show_search(is_url_mode=False)
    
    def edit_url(self):
        """Edit current URL in SAME tab"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_url = current_tab.get_url()
            self.search_overlay.show_search(prefill_text=current_url, is_url_mode=True)
    
    def handle_search(self, query):
        """Handle search/URL submission - creates NEW tab"""
        self.add_new_tab(query)
    
    def handle_url_edit(self, url):
        """Handle URL edit - navigates in SAME tab"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_tab.navigate_to(url)
    
    # ========== Events ==========
    
    def resizeEvent(self, event):
        """Handle window resize - update overlay geometry"""
        super().resizeEvent(event)
        self.search_overlay.setGeometry(0, 0, self.width(), self.height())
        self.loading_indicator.setGeometry(0, 0, self.width(), self.height())
    # ========== Download Manager ==========

    def show_downloads(self):
        """Show download manager (Ctrl+J)"""
        self.download_manager.show_download_manager()

    # ========== History Manager ==========

    def show_history(self):
        """Show history manager (Ctrl+H)"""
        self.history_manager.show_history()

    # ========== Bookmark Manager ==========

    def show_bookmarks(self):
        """Show bookmark manager (Ctrl+B)"""
        self.bookmark_manager.show()
        self.bookmark_manager.raise_()
        self.bookmark_manager.activateWindow()

    def bookmark_current_page(self):
        """Bookmark current page (Ctrl+D) - Enhanced"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            url = current_tab.get_url()
            title = current_tab.get_title()
            
            # Use enhanced bookmark manager
            self.bookmark_manager.add_bookmark(url, title)
            
            # Show confirmation
            print(f"⭐ Bookmarked: {title}")

    # ========== Developer Tools ==========

    def toggle_devtools(self):
        """Toggle developer tools (F12)"""
        self.devtools_manager.toggle_devtools()

    # ========== Private Mode ==========

    def new_private_tab(self, url=None):
        """Open new private browsing tab (Ctrl+Shift+N)"""
        self.private_tab_manager.create_private_tab(url)

    def show_private_info(self):
        """Show private mode information"""
        self.private_tab_manager.show_private_info()
    
    # ========== Session Management ==========
    
    

    def restore_session(self):
        """Restore previous session or create first tab"""
        urls = self.session_manager.load_session()
        
        if urls and len(urls) > 0:
            print(f"Restoring {len(urls)} tabs from previous session...")
            for url in urls:
                self.add_new_tab(url)
        else:
            # No session, create default tab
            self.add_new_tab()
    
    def save_session(self):
        """Save current session"""
        tabs_data = []
        for tab in self.tab_manager.tabs:
            tabs_data.append({
                'url': tab.get_url(),
                'title': tab.get_title()
            })
        
        self.session_manager.save_session(tabs_data)
    
    def save_and_close(self):
        """Save session and close browser"""
        self.save_session()
        self.close()
    
    def closeEvent(self, event):
        """Handle window close - save session"""
        self.save_session()
        event.accept()
    
    # ========== Additional Features ==========
    
    def bookmark_current_page(self):
        """Bookmark current page (Ctrl+D)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            bookmark = {
                'url': current_tab.get_url(),
                'title': current_tab.get_title()
            }
            
            # Check if already bookmarked
            if not any(b['url'] == bookmark['url'] for b in self.bookmarks):
                self.bookmarks.append(bookmark)
                self.session_manager.save_bookmarks(self.bookmarks)
                print(f"✓ Bookmarked: {bookmark['title']}")
    
    def duplicate_tab(self):
        """Duplicate current tab (Ctrl+Shift+D)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            self.add_new_tab(current_tab.get_url())
    
    def reopen_closed_tab(self):
        """Reopen last closed tab (Ctrl+Shift+T)"""
        if self.recently_closed:
            closed_tab = self.recently_closed.pop()
            self.add_new_tab(closed_tab['url'])
            print(f"✓ Reopened: {closed_tab['title']}")
    
    def find_in_page(self):
        """Find in page (Ctrl+F)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            # Simple implementation - could be enhanced with UI
            from PyQt6.QtWidgets import QInputDialog
            text, ok = QInputDialog.getText(self, "Find in Page", "Search for:")
            if ok and text:
                current_tab.findText(text)
    
    def zoom_in(self):
        """Zoom in (Ctrl++)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_zoom = current_tab.zoomFactor()
            current_tab.setZoomFactor(min(current_zoom + 0.1, 3.0))
    
    def zoom_out(self):
        """Zoom out (Ctrl+-)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_zoom = current_tab.zoomFactor()
            current_tab.setZoomFactor(max(current_zoom - 0.1, 0.25))
    
    def reset_zoom(self):
        """Reset zoom (Ctrl+0)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_tab.setZoomFactor(1.0)
    
    def toggle_fullscreen(self):
        """Toggle fullscreen (F11)"""
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
    
    def reload_page(self):
        """Reload current page (Ctrl+R)"""
        current_tab = self.tab_manager.get_current_tab()
        if current_tab:
            current_tab.reload()


def main():
    """Main entry point"""
    # Qt settings
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    
    app = QApplication(sys.argv)
    app.setApplicationName("Minimal Browser")
    app.setStyle("Fusion")
    
    # Create and show browser
    browser = MinimalBrowser()
    browser.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()