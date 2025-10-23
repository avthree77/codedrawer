# CodeDrawer

A cross-platform GUI launcher for terminal commands with concurrent execution support.

![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-blue)
![Python](https://img.shields.io/badge/python-3.7+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## Features

🚀 **Concurrent Execution** - Run multiple commands simultaneously (Flask server + worker + more)
📋 **Duplicate Actions** - Quick copy button for creating command variations
⌨️ **Keyboard Shortcuts** - Cmd/Ctrl+S (save), Cmd/Ctrl+N (new), Cmd/Ctrl+W (close)
👁️ **Live Output** - Stream command output to console in real-time
💾 **Persistent Config** - Actions saved to JSON, survive app restarts
🎨 **Clean UI** - Expandable drawer interface for editing commands
📁 **Working Directory** - Set custom working directory per action
🔄 **Multi-line Commands** - Support for complex shell scripts

## Screenshots

![CodeDrawer Interface](https://via.placeholder.com/800x500?text=CodeDrawer+Interface)

## Installation

### Prerequisites
- Python 3.7 or higher
- Tkinter (usually included with Python)

### Quick Start

1. **Download** the script:
   ```bash
   git clone https://github.com/avthree77/codedrawer.git
   cd codedrawer
   ```

2. **Run** CodeDrawer:
   ```bash
   python3 code_drawer_a_simple_button_launcher_for_terminal_commands_python_mac_os_windows_linux.py
   ```

3. **macOS Users**: Double-click `CodeDrawer.command` for easy launching

### macOS App Bundle

For macOS users, a `.app` bundle launcher is included. To install:

```bash
# Update the Python path in the launcher if needed
# Then copy to Desktop or Applications
cp -r CodeDrawer.app ~/Desktop/
```

## Usage

### Creating Actions

1. Click **"+ Add action"** or press `Cmd/Ctrl+N`
2. Enter a descriptive label
3. Click **"Edit ▾"** to expand the drawer
4. Enter your command (multi-line supported)
5. Optionally set a working directory
6. Click **"Save"** or press `Cmd/Ctrl+S`

### Running Commands

- Click **"▶ Run"** to start a command
- Click **"■ Stop"** to terminate it
- Multiple actions can run concurrently!

### Example Actions

**Start a Flask Development Server:**
```bash
cd /path/to/project
source venv/bin/activate
flask run
```

**Run a Background Worker:**
```bash
cd /path/to/project
npm run worker
```

**Git Status Check:**
```bash
git status
git log --oneline -5
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd/Ctrl+S` | Save all actions |
| `Cmd/Ctrl+N` | Add new action |
| `Cmd/Ctrl+W` | Close application |

## Configuration

Actions are stored in `actions.json` in the same directory as the script:

```json
[
  {
    "label": "My Server",
    "command": "npm start",
    "cwd": "/path/to/project",
    "shell": true
  }
]
```

## Why CodeDrawer?

Most terminal command launchers are either:
- CLI-based (not beginner-friendly)
- Platform-specific
- Require learning config formats
- Don't show live output
- Can't run multiple commands concurrently

CodeDrawer gives you a **simple GUI mission control** for all your frequently-used terminal commands.

## Technical Details

- **No external dependencies** (just Python + Tkinter)
- **Cross-platform** (macOS, Windows, Linux)
- **Thread-safe** concurrent execution
- **Live output streaming** via queues
- **Persistent storage** with JSON

## Use Cases

- 🌐 **Web Development**: Run frontend dev server + backend API + database
- 🤖 **ML/AI**: Launch Jupyter + TensorBoard + training script
- 📊 **Data Processing**: Run multiple ETL pipelines simultaneously
- 🎮 **Game Dev**: Start game server + asset compiler + log viewer
- 🔧 **DevOps**: Monitor multiple services with custom commands

## Troubleshooting

**macOS Gray Screen Issue:**
- The app requires Python 3.7+ with a modern Tkinter build
- If using macOS launcher, update the Python path in `CodeDrawer.app/Contents/MacOS/CodeDrawer`

**Commands Not Running:**
- Verify the working directory exists
- Test the command in a regular terminal first
- Check console output for error messages

**Actions Not Saving:**
- Ensure write permissions in the app directory
- Check that `actions.json` is not read-only

## Contributing

Contributions welcome! Please feel free to submit a Pull Request.

## License

MIT License - feel free to use this for personal or commercial projects.

## Credits

Built with ❤️ - Naomi's idea brought to life!

---

**Star this repo** if you find it useful! ⭐
