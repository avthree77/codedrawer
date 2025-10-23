#!/bin/bash
# CodeDrawer Launcher for macOS
# This script launches CodeDrawer from anywhere

# Path to Python 3.14
PYTHON="/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14"

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Launch the Python application
cd "$SCRIPT_DIR"

# Use Python 3.14 specifically
"$PYTHON" code_drawer_a_simple_button_launcher_for_terminal_commands_python_mac_os_windows_linux.py

# Keep the terminal open if there's an error
if [ $? -ne 0 ]; then
    echo ""
    echo "Press any key to close..."
    read -n 1
fi
