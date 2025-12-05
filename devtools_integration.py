"""
Developer Tools Integration
Integrated DevTools panel with Console, Network, Elements inspection
"""

from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
                             QPushButton, QTabWidget, QTextEdit, QLabel,
                             QLineEdit, QTreeWidget, QTreeWidgetItem, QComboBox)
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter
import re


class JSConsoleSyntaxHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for JavaScript console"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Define highlighting rules
        self.highlighting_rules = []
        
        # Keywords
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#ff79c6"))
        keyword_format.setFontWeight(QFont.Weight.Bold)
        keywords = [
            'function', 'var', 'let', 'const', 'return', 'if', 'else',
            'for', 'while', 'do', 'break', 'continue', 'switch', 'case',
            'try', 'catch', 'throw', 'new', 'this', 'typeof', 'instanceof'
        ]
        for word in keywords:
            pattern = f'\\b{word}\\b'
            self.highlighting_rules.append((re.compile(pattern), keyword_format))
        
        # Strings
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#f1fa8c"))
        self.highlighting_rules.append((re.compile(r'"[^"]*"'), string_format))
        self.highlighting_rules.append((re.compile(r"'[^']*'"), string_format))
        
        # Numbers
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#bd93f9"))
        self.highlighting_rules.append((re.compile(r'\b\d+\.?\d*\b'), number_format))
        
        # Comments
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#6272a4"))
        self.highlighting_rules.append((re.compile(r'//[^\n]*'), comment_format))
    
    def highlightBlock(self, text):
        """Apply syntax highlighting"""
        for pattern, format in self.highlighting_rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), format)


class ConsoleWidget(QWidget):
    """JavaScript Console panel"""
    
    execute_js = pyqtSignal(str)  # Signal to execute JS
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.command_history = []
        self.history_index = -1
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize console UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Console output
        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setFont(QFont("Consolas", 10))
        self.console_output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: none;
                padding: 10px;
            }
        """)
        
        # Add welcome message
        self.log_message("💻 Developer Console Ready", "info")
        self.log_message("Type JavaScript commands and press Enter to execute", "info")
        
        # Console input
        input_container = QWidget()
        input_layout = QHBoxLayout()
        input_layout.setContentsMargins(5, 5, 5, 5)
        
        prompt = QLabel(">")
        prompt.setStyleSheet("color: #6adfb5; font-weight: bold; font-size: 14px;")
        
        self.console_input = QLineEdit()
        self.console_input.setPlaceholderText("Enter JavaScript command...")
        self.console_input.returnPressed.connect(self.execute_command)
        self.console_input.setFont(QFont("Consolas", 11))
        self.console_input.setStyleSheet("""
            QLineEdit {
                background-color: #2a2a2a;
                color: #d4d4d4;
                border: 2px solid #3a5a5a;
                border-radius: 5px;
                padding: 8px;
            }
            QLineEdit:focus {
                border: 2px solid #6a9fb5;
            }
        """)
        
        clear_btn = QPushButton("🗑")
        clear_btn.setFixedSize(30, 30)
        clear_btn.clicked.connect(self.clear_console)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #3a3a3a;
                border: 1px solid #5a5a5a;
                border-radius: 5px;
                color: #d4d4d4;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
        """)
        
        input_layout.addWidget(prompt)
        input_layout.addWidget(self.console_input)
        input_layout.addWidget(clear_btn)
        input_container.setLayout(input_layout)
        
        layout.addWidget(self.console_output)
        layout.addWidget(input_container)
        
        self.setLayout(layout)
    
    def execute_command(self):
        """Execute JavaScript command"""
        command = self.console_input.text().strip()
        
        if not command:
            return
        
        # Add to history
        self.command_history.append(command)
        self.history_index = len(self.command_history)
        
        # Display command
        self.log_message(f"> {command}", "command")
        
        # Emit signal to execute
        self.execute_js.emit(command)
        
        # Clear input
        self.console_input.clear()
    
    def log_message(self, message, msg_type="log"):
        """Add message to console output"""
        cursor = self.console_output.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        
        # Color based on type
        colors = {
            "log": "#d4d4d4",
            "info": "#6adfb5",
            "warn": "#f1fa8c",
            "error": "#ff5555",
            "command": "#8be9fd",
            "result": "#50fa7b"
        }
        
        color = colors.get(msg_type, "#d4d4d4")
        
        # Format message
        html = f'<span style="color: {color};">{message}</span><br>'
        cursor.insertHtml(html)
        
        # Scroll to bottom
        self.console_output.setTextCursor(cursor)
        self.console_output.ensureCursorVisible()
    
    def log_result(self, result):
        """Log JavaScript execution result"""
        if result:
            self.log_message(f"← {result}", "result")
    
    def log_error(self, error):
        """Log error message"""
        self.log_message(f"✗ Error: {error}", "error")
    
    def clear_console(self):
        """Clear console output"""
        self.console_output.clear()
        self.log_message("Console cleared", "info")
    
    def keyPressEvent(self, event):
        """Handle keyboard events for history navigation"""
        if self.console_input.hasFocus():
            if event.key() == Qt.Key.Key_Up:
                # Previous command
                if self.history_index > 0:
                    self.history_index -= 1
                    self.console_input.setText(self.command_history[self.history_index])
                return
            elif event.key() == Qt.Key.Key_Down:
                # Next command
                if self.history_index < len(self.command_history) - 1:
                    self.history_index += 1
                    self.console_input.setText(self.command_history[self.history_index])
                elif self.history_index == len(self.command_history) - 1:
                    self.history_index = len(self.command_history)
                    self.console_input.clear()
                return
        
        super().keyPressEvent(event)


class NetworkWidget(QWidget):
    """Network monitor panel"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize network monitor UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Toolbar
        toolbar = QWidget()
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setContentsMargins(5, 5, 5, 5)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(['All', 'XHR', 'JS', 'CSS', 'Img', 'Media', 'Font', 'Doc'])
        self.filter_combo.setStyleSheet("""
            QComboBox {
                background-color: #2a2a2a;
                color: #d4d4d4;
                border: 1px solid #3a5a5a;
                border-radius: 5px;
                padding: 5px 10px;
            }
        """)
        
        clear_btn = QPushButton("🗑 Clear")
        clear_btn.clicked.connect(self.clear_requests)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a2a2a;
                color: #d4d4d4;
                border: 1px solid #3a5a5a;
                border-radius: 5px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #3a5a5a;
            }
        """)
        
        self.status_label = QLabel("0 requests")
        self.status_label.setStyleSheet("color: #8ab8a8; font-size: 11px;")
        
        toolbar_layout.addWidget(self.filter_combo)
        toolbar_layout.addWidget(clear_btn)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self.status_label)
        toolbar.setLayout(toolbar_layout)
        
        # Request list
        self.request_tree = QTreeWidget()
        self.request_tree.setHeaderLabels(['Method', 'URL', 'Status', 'Type', 'Size', 'Time'])
        self.request_tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #3a5a5a;
                alternate-background-color: #252525;
            }
            QTreeWidget::item:selected {
                background-color: #3a5a5a;
            }
            QHeaderView::section {
                background-color: #2a2a2a;
                color: #d4d4d4;
                border: 1px solid #3a5a5a;
                padding: 5px;
            }
        """)
        
        layout.addWidget(toolbar)
        layout.addWidget(self.request_tree)
        
        self.setLayout(layout)
    
    def add_request(self, method, url, status, req_type, size, time):
        """Add network request to list"""
        item = QTreeWidgetItem(self.request_tree)
        item.setText(0, method)
        item.setText(1, url)
        item.setText(2, str(status))
        item.setText(3, req_type)
        item.setText(4, size)
        item.setText(5, f"{time}ms")
        
        # Color code by status
        if status >= 200 and status < 300:
            item.setForeground(2, QColor("#50fa7b"))
        elif status >= 300 and status < 400:
            item.setForeground(2, QColor("#f1fa8c"))
        else:
            item.setForeground(2, QColor("#ff5555"))
        
        self.update_status()
    
    def clear_requests(self):
        """Clear all requests"""
        self.request_tree.clear()
        self.update_status()
    
    def update_status(self):
        """Update status label"""
        count = self.request_tree.topLevelItemCount()
        self.status_label.setText(f"{count} requests")


class ElementsWidget(QWidget):
    """DOM Elements inspector panel"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize elements inspector UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Toolbar
        toolbar = QWidget()
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setContentsMargins(5, 5, 5, 5)
        
        info_label = QLabel("🔍 Element Inspector")
        info_label.setStyleSheet("color: #6adfb5; font-weight: bold;")
        
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_dom)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a2a2a;
                color: #d4d4d4;
                border: 1px solid #3a5a5a;
                border-radius: 5px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #3a5a5a;
            }
        """)
        
        toolbar_layout.addWidget(info_label)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(refresh_btn)
        toolbar.setLayout(toolbar_layout)
        
        # DOM tree (simplified)
        self.dom_text = QTextEdit()
        self.dom_text.setReadOnly(True)
        self.dom_text.setFont(QFont("Consolas", 10))
        self.dom_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #3a5a5a;
            }
        """)
        
        self.dom_text.setPlainText("""
📄 DOM Structure Inspector

Click "Refresh" to inspect current page structure.

Features:
• View HTML structure
• Inspect elements
• CSS properties
• Computed styles

Note: Full DOM inspection requires page cooperation.
Use browser's built-in DevTools (F12) for full features.
        """)
        
        layout.addWidget(toolbar)
        layout.addWidget(self.dom_text)
        
        self.setLayout(layout)
    
    def refresh_dom(self):
        """Refresh DOM structure (simplified)"""
        self.dom_text.setPlainText("Refreshing DOM structure...\n(Feature in development)")


class DevToolsPanel(QWidget):
    """Main Developer Tools panel with tabs"""
    
    execute_js = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize DevTools panel UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Tab widget
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 2px solid #3a5a5a;
                background-color: #1a1a1a;
            }
            QTabBar::tab {
                background-color: #2a2a2a;
                color: #d4d4d4;
                padding: 8px 20px;
                border: 1px solid #3a5a5a;
                border-bottom: none;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background-color: #1a1a1a;
                color: #6adfb5;
                border-bottom: 2px solid #6adfb5;
            }
            QTabBar::tab:hover {
                background-color: #3a3a3a;
            }
        """)
        
        # Console tab
        self.console = ConsoleWidget()
        self.console.execute_js.connect(self.execute_js.emit)
        self.tabs.addTab(self.console, "💻 Console")
        
        # Network tab
        self.network = NetworkWidget()
        self.tabs.addTab(self.network, "🌐 Network")
        
        # Elements tab
        self.elements = ElementsWidget()
        self.tabs.addTab(self.elements, "🔍 Elements")
        
        # Info tab
        info_widget = QWidget()
        info_layout = QVBoxLayout()
        info_text = QLabel("""
<h2 style="color: #6adfb5;">🛠 Developer Tools</h2>
<p style="color: #d4d4d4;">
<b>Console:</b> Execute JavaScript commands<br>
<b>Network:</b> Monitor network requests<br>
<b>Elements:</b> Inspect DOM structure<br><br>

<b>Tips:</b><br>
• Use Console to test JavaScript code<br>
• Monitor network activity in real-time<br>
• Press F12 to toggle DevTools<br>
• Press Ctrl+Shift+I for full browser DevTools
</p>
        """)
        info_text.setWordWrap(True)
        info_text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        info_text.setStyleSheet("padding: 20px; color: #d4d4d4;")
        info_layout.addWidget(info_text)
        info_widget.setLayout(info_layout)
        self.tabs.addTab(info_widget, "ℹ️ Info")
        
        layout.addWidget(self.tabs)
        self.setLayout(layout)
    
    def log_console(self, message, msg_type="log"):
        """Log message to console"""
        self.console.log_message(message, msg_type)
    
    def log_network_request(self, method, url, status=200, req_type="xhr", size="0 KB", time=0):
        """Log network request"""
        self.network.add_request(method, url, status, req_type, size, time)


class DevToolsManager:
    """
    Developer Tools Manager
    Integrates DevTools with browser tabs
    """
    
    def __init__(self, parent_widget):
        self.parent = parent_widget
        self.devtools_panel = None
        self.splitter = None
        self.is_visible = False
        self.current_page = None
    
    def setup_devtools(self, main_layout, tab_stack):
        """Setup DevTools in main window"""
        # Create splitter
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Add tab stack to splitter
        self.splitter.addWidget(tab_stack)
        
        # Create DevTools panel
        self.devtools_panel = DevToolsPanel()
        self.devtools_panel.setMinimumHeight(200)
        self.devtools_panel.hide()
        
        # Connect JS execution
        self.devtools_panel.execute_js.connect(self.execute_javascript)
        
        # Add to splitter
        self.splitter.addWidget(self.devtools_panel)
        
        # Set sizes (90% browser, 10% devtools when shown)
        self.splitter.setSizes([900, 100])
        
        return self.splitter
    
    def toggle_devtools(self):
        """Toggle DevTools visibility"""
        if self.is_visible:
            self.hide_devtools()
        else:
            self.show_devtools()
    
    def show_devtools(self):
        """Show DevTools panel"""
        self.devtools_panel.show()
        self.is_visible = True
        self.devtools_panel.log_console("DevTools opened", "info")
    
    def hide_devtools(self):
        """Hide DevTools panel"""
        self.devtools_panel.hide()
        self.is_visible = False
    
    def set_current_page(self, web_page):
        """Set current page for DevTools"""
        self.current_page = web_page
        
        # Connect page signals for console/network monitoring
        if web_page:
            web_page.loadFinished.connect(self.on_page_loaded)
    
    def execute_javascript(self, code):
        """Execute JavaScript code in current page"""
        if not self.current_page:
            self.devtools_panel.console.log_error("No page selected")
            return
        
        def handle_result(result):
            if result is not None:
                self.devtools_panel.console.log_result(str(result))
            else:
                self.devtools_panel.console.log_result("undefined")
        
        # Execute JS
        self.current_page.runJavaScript(code, handle_result)
    
    def on_page_loaded(self, success):
        """Handle page load completion"""
        if success:
            self.devtools_panel.log_console(f"✓ Page loaded successfully", "info")
            
            # Inject console.log interceptor
            self.inject_console_interceptor()
    
    def inject_console_interceptor(self):
        """Inject JavaScript to capture console.log"""
        if not self.current_page:
            return
        
        js_code = """
        (function() {
            var oldLog = console.log;
            console.log = function(...args) {
                oldLog.apply(console, args);
                // Send to DevTools (would need bridge)
                window._devtools_log = args.join(' ');
            };
        })();
        """
        
        self.current_page.runJavaScript(js_code)


# Integration instructions for main.py:
"""
1. Import in main.py:
   from devtools_integration import DevToolsManager

2. In MinimalBrowser.init_ui(), replace tab_stack setup:
   # Create DevTools manager
   self.devtools_manager = DevToolsManager(central_widget)
   
   # Setup DevTools (returns splitter with tab_stack + devtools)
   self.tab_stack = QStackedWidget()
   splitter = self.devtools_manager.setup_devtools(main_layout, self.tab_stack)
   
   main_layout.addWidget(splitter)  # Instead of tab_stack directly

3. In add_new_tab(), connect page to DevTools:
   browser_tab.loadFinished.connect(
       lambda: self.devtools_manager.set_current_page(browser_tab.page())
   )

4. Add keyboard shortcut in setup_shortcuts():
   QShortcut(QKeySequence("F12"), self, self.devtools_manager.toggle_devtools)
   QShortcut(QKeySequence("Ctrl+Shift+I"), self, self.devtools_manager.toggle_devtools)

5. Optional: Log network requests in browser_tab.py
   # In BrowserTab class
   self.page().profile().downloadRequested.connect(
       lambda req: self.devtools_manager.log_network_request(
           "GET", req.url().toString()
       )
   )
"""