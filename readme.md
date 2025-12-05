# 🌊 Minimal Browser - Fluidic Matrix Edition

A minimalist, keyboard-driven browser with unique visual effects, designed for Hyprland on Manjaro Linux.

## ✨ Features

### 🎨 Visual Effects
- **Bio-Luminescent Search Bar** - Organic glowing search with animated fibers
- **Kuchiyose Loading Indicator** - Naruto-inspired summoning seal animation
- **Fluidic Matrix Sidebar** - Liquid UI with floating bubble tabs and ripple effects

### 🔐 Persistent Storage
- **Session Management** - Automatically saves and restores tabs
- **Cookie Storage** - Persistent login sessions (stays logged in!)
- **Bookmark System** - Save favorite pages
- **Recently Closed Tabs** - Reopen accidentally closed tabs

### ⌨️ Keyboard Shortcuts

#### Navigation
- `Ctrl + -` - Back
- `Ctrl + =` - Forward
- `Ctrl + R` - Reload page

#### Tabs
- `Ctrl + N` - New tab
- `Ctrl + W` - Close tab
- `Ctrl + T` - Search (opens new tab)
- `Ctrl + U` - Edit URL (same tab)
- `Ctrl + Tab` - Next tab
- `Ctrl + Shift + Tab` - Previous tab
- `Ctrl + 1-9` - Jump to tab 1-9
- `Ctrl + Shift + D` - Duplicate tab
- `Ctrl + Shift + T` - Reopen closed tab

#### Sidebar
- `Ctrl + `` ` - Toggle sidebar
- **Home Button** (⌂) - Go to Google.com
- **Back/Forward Buttons** (◀/▶) - Navigate history
- **New Tab Button** (+) - Create new tab
- **Drag & Drop** - Reorder tabs by dragging bubbles

#### Additional Features
- `Ctrl + D` - Bookmark current page
- `Ctrl + F` - Find in page
- `Ctrl + +` - Zoom in
- `Ctrl + -` - Zoom out (Note: conflicts with Back, use carefully)
- `Ctrl + 0` - Reset zoom
- `F11` - Fullscreen mode
- `ESC` - Cancel search/dialogs

## 📁 File Structure

```
browser/
├── main.py                  # Main application entry point
├── config.py               # Configuration & shortcuts
├── browser_tab.py          # Browser tab component
├── tab_manager.py          # Tab management & fluidic sidebar
├── search_overlay.py       # Bio-luminescent search overlay
├── loading_indicator.py    # Kuchiyose loading animation
└── session_manager.py      # Persistent storage handler
```

## 🚀 Installation

### Dependencies
```bash
# Manjaro/Arch Linux
sudo pacman -S python-pyqt6 python-pyqt6-webengine

# Or using pip
pip install PyQt6 PyQt6-WebEngine
```

### Running
```bash
python main.py
```

### Optional: Create Desktop Entry
```bash
# Create launcher
cat > ~/.local/share/applications/minimal-browser.desktop << EOF
[Desktop Entry]
Name=Minimal Browser
Comment=Keyboard-driven minimalist browser
Exec=/usr/bin/python /path/to/main.py
Icon=web-browser
Type=Application
Categories=Network;WebBrowser;
EOF
```

## 💾 Data Storage

Browser data is stored in:
```
~/.config/minimal-browser/
├── session.json           # Tab URLs & state
├── bookmarks.json         # Saved bookmarks
└── profile/              # Cookies, cache, storage
    ├── cache/
    └── cookies/
```

## 🎯 Usage Tips

### Session Management
- Sessions are **automatically saved** when you close the browser
- All tabs will be **restored** on next launch
- **Cookies persist** - you stay logged in!

### Tab Management
- Use sidebar for visual tab management
- Drag tab bubbles to reorder
- Recently closed tabs stack (max 10)

### Bookmark Workflow
1. Navigate to page
2. Press `Ctrl + D`
3. Bookmarks saved to `~/.config/minimal-browser/bookmarks.json`

### Fullscreen Browsing
- Press `F11` for distraction-free browsing
- Press `F11` again or `ESC` to exit

## 🎨 Visual Effects Details

### Bio-Luminescent Search
- Organic gel-like shape with wavy edges
- 30 animated fiber strands
- Independent brightness pulsing
- Cyan/teal color scheme
- Smooth 33 FPS animation

### Kuchiyose Loading
- Seal formation (progressive drawing)
- Kanji symbols: 召喚術印
- Smoke particle system
- Chibi mascot reveal
- 60 FPS animation

### Fluidic Sidebar
- 40 floating particles
- Bubble tabs with glass effect
- Ripple effect on tab close
- Drag & drop reordering
- Continuous fluid motion

## 🐛 Troubleshooting

### Cookies Not Persisting
- Check `~/.config/minimal-browser/profile/` exists
- Ensure write permissions
- Profile is shared across all tabs

### Slow Performance
- Reduce particle count in `tab_manager.py` (line ~270)
- Increase animation timer intervals
- Disable effects if needed

### Drag & Drop Not Working
- Click and hold on tab bubble
- Drag vertically to reorder
- Release to drop in new position

## 🔧 Customization

### Change Colors
Edit `search_overlay.py` and `tab_manager.py`:
- Search bar: `QColor(100, 255, 200)` → your RGB
- Sidebar: Gradient colors in `paintEvent`

### Adjust Animation Speed
- Search fibers: `wave_speed` in `BioluminescentFiber`
- Loading seal: `self.progress +=` values
- Sidebar particles: `vx`, `vy` in `FluidParticle`

### Default Homepage
Edit `config.py`:
```python
DEFAULT_URL = "https://www.google.com"  # Change this
```

## 📝 Future Enhancements

Potential features to add:
- Workspace integration (Hyprland IPC)
- Bookmark manager UI
- Download manager
- History viewer
- Developer tools integration
- Extensions/plugins system
- Multiple profiles
- Private/Incognito mode

## 🤝 Contributing

This is a personal project, but suggestions and improvements are welcome!

## 📄 License

Free to use and modify for personal use.

## 🎉 Credits

Inspired by:
- Naruto's Kuchiyose no Jutsu
- Bioluminescent organisms
- Fluid dynamics
- Hyprland minimalist philosophy

---

**Made with 💙 for keyboard-driven browsing on Hyprland**