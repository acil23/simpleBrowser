"""
Session Manager
Handles persistent storage for tabs, cookies, and browser state
"""

import json
import os
from pathlib import Path
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEngineProfile


class SessionManager(QObject):
    """Manages browser sessions and persistent data"""
    
    session_restored = pyqtSignal(list)  # Emits list of URLs to restore
    
    def __init__(self):
        super().__init__()
        
        # Setup persistent storage directory
        self.config_dir = Path.home() / ".config" / "minimal-browser"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.session_file = self.config_dir / "session.json"
        self.profile_dir = self.config_dir / "profile"
        self.profile_dir.mkdir(exist_ok=True)
        
        # Create persistent profile
        self.profile = QWebEngineProfile("MinimalBrowserProfile")
        self.profile.setPersistentStoragePath(str(self.profile_dir))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )
        
        # Enable persistent storage
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.profile.setCachePath(str(self.profile_dir / "cache"))
        
        # Enable features for OAuth/Sign-in popups
        settings = self.profile.settings()
        settings.setAttribute(settings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(settings.WebAttribute.JavascriptCanOpenWindows, True)
        settings.setAttribute(settings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(settings.WebAttribute.AllowWindowActivationFromJavaScript, True)
        settings.setAttribute(settings.WebAttribute.JavascriptCanAccessClipboard, True)
        settings.setAttribute(settings.WebAttribute.ShowScrollBars, True)
        settings.setAttribute(settings.WebAttribute.PluginsEnabled, True)
        
        # Modern web features
        settings.setAttribute(settings.WebAttribute.WebGLEnabled, True)
        settings.setAttribute(settings.WebAttribute.Accelerated2dCanvasEnabled, True)
        settings.setAttribute(settings.WebAttribute.AutoLoadImages, True)

        # Enable fullscreen support
        settings.setAttribute(settings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(settings.WebAttribute.PlaybackRequiresUserGesture, False)
        
    def get_profile(self):
        """Get the persistent web engine profile"""
        return self.profile
    
    def save_session(self, tabs_data):
        """
        Save current session
        Args:
            tabs_data: List of dict with {'url': str, 'title': str}
        """
        session = {
            'tabs': tabs_data,
            'active_tab': 0  # Could track which tab was active
        }
        
        try:
            with open(self.session_file, 'w', encoding='utf-8') as f:
                json.dump(session, f, indent=2, ensure_ascii=False)
            print(f"✓ Session saved: {len(tabs_data)} tabs")
        except Exception as e:
            print(f"✗ Failed to save session: {e}")
    
    def load_session(self):
        """
        Load saved session
        Returns:
            List of URLs to restore, or None if no session
        """
        if not self.session_file.exists():
            return None
        
        try:
            with open(self.session_file, 'r', encoding='utf-8') as f:
                session = json.load(f)
            
            tabs = session.get('tabs', [])
            print(f"✓ Session loaded: {len(tabs)} tabs")
            
            return [tab['url'] for tab in tabs]
        except Exception as e:
            print(f"✗ Failed to load session: {e}")
            return None
    
    def clear_session(self):
        """Clear saved session"""
        if self.session_file.exists():
            self.session_file.unlink()
            print("✓ Session cleared")
    
    def save_bookmarks(self, bookmarks):
        """Save bookmarks"""
        bookmark_file = self.config_dir / "bookmarks.json"
        try:
            with open(bookmark_file, 'w', encoding='utf-8') as f:
                json.dump(bookmarks, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"✗ Failed to save bookmarks: {e}")
    
    def load_bookmarks(self):
        """Load bookmarks"""
        bookmark_file = self.config_dir / "bookmarks.json"
        if not bookmark_file.exists():
            return []
        
        try:
            with open(bookmark_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"✗ Failed to load bookmarks: {e}")
            return []
    
    def get_storage_info(self):
        """Get storage directory info"""
        return {
            'config_dir': str(self.config_dir),
            'profile_dir': str(self.profile_dir),
            'session_file': str(self.session_file)
        }