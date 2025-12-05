"""
Browser Tab Component
Individual tab with web view
"""

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEnginePage
from config import DEFAULT_URL, SEARCH_ENGINE


class BrowserTab(QWebEngineView):
    """Single browser tab with web engine"""
    
    # Signal untuk loading state
    loading_started = pyqtSignal()
    loading_finished = pyqtSignal()
    new_tab_requested = pyqtSignal(str)  # For popup windows
    fullscreen_requested = pyqtSignal(bool)
    
    def __init__(self, url=None, profile=None):
        super().__init__()
        
        # Use persistent profile if provided
        if profile:
            page = QWebEnginePage(profile, self)
            self.setPage(page)
            
            # Connect popup handler
            page.newWindowRequested.connect(self.handle_new_window)

            page.fullScreenRequested.connect(self.handle_fullscreen_request)
        
        # Connect loading signals
        self.loadStarted.connect(self.on_load_started)
        self.loadFinished.connect(self.on_load_finished)
        
        if url:
            self.navigate_to(url)
        else:
            self.setUrl(QUrl(DEFAULT_URL))
    
    def handle_new_window(self, request):
        """Handle popup windows (OAuth, Sign-in dialogs)"""
        url = request.requestedUrl().toString()
        print(f"🔗 Popup requested: {url}")
        
        # Open in new tab
        self.new_tab_requested.emit(url)
        
        # Accept the request
        request.openIn(self.page())

    def handle_fullscreen_request(self, request):
        """Handle fullscreen requests from videos"""
        request.accept()  # CRITICAL: Must accept the request
        self.fullscreen_requested.emit(request.toggleOn())
    
    def on_load_started(self):
        """Called when page starts loading"""
        self.loading_started.emit()
    
    def on_load_finished(self, success):
        """Called when page finishes loading"""
        self.loading_finished.emit()
        
    def navigate_to(self, url_or_query):
        """
        Navigate to URL or perform search
        Args:
            url_or_query: Either a URL or search query
        """
        text = url_or_query.strip()
        
        # Check if it's a URL (contains dot and no spaces)
        if '.' in text and ' ' not in text:
            if not text.startswith(('http://', 'https://')):
                text = 'https://' + text
            url = QUrl(text)
        else:
            # It's a search query
            search_url = f"{SEARCH_ENGINE}{text.replace(' ', '+')}"
            url = QUrl(search_url)
        
        self.setUrl(url)
    
    def get_title(self):
        """Get current page title"""
        return self.title() or "New Tab"
    
    def get_url(self):
        """Get current URL"""
        return self.url().toString()