"""
Configuration file for Minimal Browser
Keyboard shortcuts and settings
"""

# Keyboard shortcuts configuration
# Add new shortcuts
SHORTCUTS = {
    # Navigation
    'back': 'Ctrl+-',
    'forward': 'Ctrl+=',
    
    # Tab management
    'new_tab': 'Ctrl+N',
    'close_tab': 'Ctrl+W',
    'next_tab': 'Ctrl+Tab',
    'previous_tab': 'Ctrl+Shift+Tab',
    'toggle_sidebar': 'Ctrl+`',
    
    # Search and URL
    'search': 'Ctrl+T',
    'edit_url': 'Ctrl+U',
    
    # ✅ NEW: Enhanced features
    'downloads': 'Ctrl+J',
    'history': 'Ctrl+H',
    'bookmarks': 'Ctrl+B',
    'bookmark_page': 'Ctrl+D',
    'devtools': 'F12',
    'devtools_alt': 'Ctrl+Shift+I',
    'private_tab': 'Ctrl+Shift+N',
    
    # Direct tab access
    'tab_1': 'Ctrl+1',
    'tab_2': 'Ctrl+2',
    'tab_3': 'Ctrl+3',
    'tab_4': 'Ctrl+4',
    'tab_5': 'Ctrl+5',
    'tab_6': 'Ctrl+6',
    'tab_7': 'Ctrl+7',
    'tab_8': 'Ctrl+8',
    'tab_9': 'Ctrl+9',
}

# Browser settings
DEFAULT_URL = "https://www.google.com"
SEARCH_ENGINE = "https://www.google.com/search?q="

# UI Settings
SIDEBAR_WIDTH = 250
SIDEBAR_VISIBLE_DEFAULT = False

# Styling
DARK_THEME = {
    'background': '#1a1a1a',
    'foreground': '#ffffff',
    'accent': '#6a9fb5',
    'border': '#333333',
    'hover': '#353535',
    'active': '#3a3a3a',
}