#!/usr/bin/env python3
"""
CodeDrawer – a tiny, cross‑platform launcher for terminal commands with an edit drawer.

• One window with a list of actions. Each action shows:
    - A label
    - Run ▶ button
    - Edit ▾ toggle that slides open a drawer where you can edit the command text
      (multi‑line supported) and optional working directory.

• Commands run in a real shell (bash/zsh on macOS/Linux; cmd on Windows), so things like
  `cd` + `npm run ...` work as you expect.

• Output is streamed live into the console pane at the bottom.
• Add new actions, rename, save to disk. Your actions persist in actions.json.
• Stop a running command.

No external dependencies (Tkinter only). Tested on macOS; should also run on Windows/Linux.

First run: creates actions.json with a sample action using your example.

— Naomi’s idea brought to life by CodeDrawer ❤ —
"""

import json
import os
import platform
import queue
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional

try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
    from tkinter.scrolledtext import ScrolledText
except Exception as e:
    print("Tkinter is required to run this app.")
    raise

APP_TITLE = "CodeDrawer"
CONFIG_FILE = Path(__file__).with_name("actions.json")

DEFAULT_ACTIONS = [
    {
        "label": "Echo demo",
        "command": "echo Hello from CodeDrawer! && echo Your shell is: $SHELL",
        "cwd": "",
        "shell": True,
    },
    {
        "label": "List files",
        "command": "ls -la",
        "cwd": "",
        "shell": True,
    },
    {
        "label": "Python version",
        "command": "python3 --version && which python3",
        "cwd": "",
        "shell": True,
    },
]


def ensure_config_exists():
    if not CONFIG_FILE.exists():
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_ACTIONS, f, indent=2)


def load_actions() -> List[dict]:
    ensure_config_exists()
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_actions(actions: List[dict]):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(actions, f, indent=2)


@dataclass
class Action:
    label: str
    command: str
    cwd: str = ""
    shell: bool = True

    @staticmethod
    def from_dict(d: dict) -> "Action":
        return Action(
            label=d.get("label", "Untitled"),
            command=d.get("command", ""),
            cwd=d.get("cwd", ""),
            shell=bool(d.get("shell", True)),
        )

    def to_dict(self) -> dict:
        return asdict(self)


class Runner:
    """Runs a command in a background thread and streams output to a queue."""

    def __init__(self, output_queue: "queue.Queue[str]", label: str = ""):
        self.proc: Optional[subprocess.Popen] = None
        self.thread: Optional[threading.Thread] = None
        self.out_q: "queue.Queue[str]" = output_queue
        self.running = False
        self.label = label  # For identifying which action is running

    def _shell_command(self, cmd: str) -> List[str]:
        system = platform.system()
        if system == "Windows":
            return ["cmd", "/c", cmd]
        else:
            # Use the user's login shell if available, fall back to bash
            sh = os.environ.get("SHELL") or "/bin/bash"
            # -c to run the command string
            return [sh, "-c", cmd]

    def start(self, command: str, cwd: str = "", use_shell: bool = True):
        if self.running:
            self.out_q.put(f"\n[!] '{self.label}' is already running. Stop it first.\n")
            return

        self.running = True
        # Add a header to show which action is starting
        header = f"\n{'='*60}\n[▶] Starting: {self.label}\n{'='*60}\n"
        self.out_q.put(header)

        def _run():
            try:
                popen_args = {
                    "stdout": subprocess.PIPE,
                    "stderr": subprocess.STDOUT,
                    "text": True,
                    "cwd": cwd if cwd else None,
                }
                if use_shell:
                    args = self._shell_command(command)
                    self.proc = subprocess.Popen(args, **popen_args)
                else:
                    # When not using shell, split the command safely. Minimal support here.
                    self.proc = subprocess.Popen(command.split(), **popen_args)

                assert self.proc.stdout is not None
                for line in self.proc.stdout:
                    self.out_q.put(line)

                rc = self.proc.wait()
                self.out_q.put(f"\n[✓] '{self.label}' exited with code {rc}\n")
            except FileNotFoundError as e:
                self.out_q.put(f"[!] '{self.label}' FileNotFoundError: {e}\n")
            except Exception as e:
                self.out_q.put(f"[!] '{self.label}' Error: {e}\n")
            finally:
                self.running = False
                self.proc = None

        self.thread = threading.Thread(target=_run, daemon=True)
        self.thread.start()

    def stop(self):
        if self.proc and self.running:
            try:
                if platform.system() == "Windows":
                    self.proc.terminate()
                else:
                    os.kill(self.proc.pid, signal.SIGTERM)
                self.out_q.put(f"\n[✗] '{self.label}' - Sent terminate signal.\n")
            except Exception as e:
                self.out_q.put(f"[!] '{self.label}' - Could not stop process: {e}\n")
        else:
            self.out_q.put(f"[i] '{self.label}' - No process is running.\n")


class ActionRow(ttk.Frame):
    def __init__(self, master, action: Action, on_update, on_delete, on_duplicate, output_queue: "queue.Queue[str]", *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.action = action
        self.on_update = on_update
        self.on_delete = on_delete
        self.on_duplicate = on_duplicate
        self.output_queue = output_queue
        # Each action gets its own runner for concurrent execution
        self.runner = Runner(output_queue, label=action.label)
        self.drawer_open = tk.BooleanVar(value=False)

        # Top row
        self.label_var = tk.StringVar(value=self.action.label)
        self.label_entry = ttk.Entry(self, textvariable=self.label_var, width=34)
        self.label_entry.grid(row=0, column=0, padx=6, pady=(6,2), sticky="w")

        self.run_btn = ttk.Button(self, text="▶ Run", command=self.run)
        self.run_btn.grid(row=0, column=1, padx=6, pady=(6,2))

        self.stop_btn = ttk.Button(self, text="■ Stop", command=self.runner.stop)
        self.stop_btn.grid(row=0, column=2, padx=6, pady=(6,2))

        self.edit_btn = ttk.Checkbutton(self, text="Edit ▾", variable=self.drawer_open, command=self.toggle_drawer, style="Toolbutton")
        self.edit_btn.grid(row=0, column=3, padx=6, pady=(6,2))

        self.duplicate_btn = ttk.Button(self, text="Duplicate", command=self.duplicate)
        self.duplicate_btn.grid(row=0, column=4, padx=6, pady=(6,2))

        self.delete_btn = ttk.Button(self, text="Delete", command=self.delete)
        self.delete_btn.grid(row=0, column=5, padx=6, pady=(6,2))

        # Drawer (hidden by default)
        self.drawer = ttk.Frame(self)
        # Command text
        self.cmd_label = ttk.Label(self.drawer, text="Command (multi-line OK):")
        self.cmd_label.grid(row=0, column=0, sticky="w")
        self.cmd_text = ScrolledText(self.drawer, height=5, width=80)
        self.cmd_text.insert("1.0", self.action.command)
        self.cmd_text.grid(row=1, column=0, columnspan=4, pady=4, sticky="we")

        # CWD
        self.cwd_label = ttk.Label(self.drawer, text="Working directory (optional):")
        self.cwd_label.grid(row=2, column=0, sticky="w")
        self.cwd_var = tk.StringVar(value=self.action.cwd)
        self.cwd_entry = ttk.Entry(self.drawer, textvariable=self.cwd_var, width=60)
        self.cwd_entry.grid(row=2, column=1, sticky="we", padx=4)
        self.cwd_btn = ttk.Button(self.drawer, text="Browse…", command=self.choose_cwd)
        self.cwd_btn.grid(row=2, column=2, sticky="w")

        # Shell checkbox (advanced)
        self.shell_var = tk.BooleanVar(value=self.action.shell)
        self.shell_chk = ttk.Checkbutton(self.drawer, text="Run in shell (recommended)", variable=self.shell_var)
        self.shell_chk.grid(row=3, column=0, pady=4, sticky="w")

        # Save/Reset
        self.save_btn = ttk.Button(self.drawer, text="Save", command=self.save)
        self.save_btn.grid(row=3, column=2, pady=4, sticky="e")
        self.reset_btn = ttk.Button(self.drawer, text="Reset", command=self.reset)
        self.reset_btn.grid(row=3, column=3, pady=4, sticky="w")

        self.columnconfigure(0, weight=1)
        self.drawer.columnconfigure(0, weight=1)
        self.drawer.columnconfigure(1, weight=1)

        # Start periodic status update after all widgets are created
        self._update_status()

    def toggle_drawer(self):
        if self.drawer_open.get():
            self.drawer.grid(row=1, column=0, columnspan=6, padx=6, pady=(0,8), sticky="we")
        else:
            self.drawer.grid_forget()

    def _update_status(self):
        """Update the status indicator based on runner state"""
        # TEMPORARILY DISABLED FOR DEBUGGING
        return

        if self.runner.running:
            self.status_label.configure(foreground="green", text="●")
            self.run_btn.configure(state=tk.DISABLED)
            self.stop_btn.configure(state=tk.NORMAL)
        else:
            self.status_label.configure(foreground="gray", text="●")
            self.run_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)

        # Schedule next update
        self.after(250, self._update_status)

    def choose_cwd(self):
        directory = filedialog.askdirectory()
        if directory:
            self.cwd_var.set(directory)

    def current_command(self) -> str:
        # Normalize newlines to preserve multi-line shell execution
        return self.cmd_text.get("1.0", "end-1c")

    def run(self):
        # Immediately persist label in case user typed
        self.action.label = self.label_var.get().strip() or "Untitled"
        self.save()  # persist current command/cwd/shell
        cmd = self.action.command.strip()
        if not cmd:
            messagebox.showwarning(APP_TITLE, "Command is empty.")
            return

        cwd = self.action.cwd.strip()
        if cwd and not os.path.isdir(cwd):
            messagebox.showerror(APP_TITLE, f"Directory not found: {cwd}")
            return

        self.runner.start(command=cmd, cwd=cwd, use_shell=self.action.shell)

    def save(self):
        self.action.label = self.label_var.get().strip() or "Untitled"
        self.action.command = self.current_command()
        self.action.cwd = self.cwd_var.get().strip()
        self.action.shell = bool(self.shell_var.get())
        # Update runner label to match action label
        self.runner.label = self.action.label
        self.on_update(self)

    def reset(self):
        # Reload from disk (via provided callback asking the app for latest stored data)
        self.on_update(self, reload_from_disk=True)

    def duplicate(self):
        self.on_duplicate(self)

    def delete(self):
        if messagebox.askyesno(APP_TITLE, f"Delete action '{self.action.label}'? This cannot be undone."):
            self.on_delete(self)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("980x640")
        self.minsize(820, 560)
        self.style = ttk.Style(self)
        if platform.system() == "Darwin":
            self.style.theme_use("aqua")
        else:
            # fallback theme
            try:
                self.style.theme_use("clam")
            except tk.TclError:
                pass

        # Data
        self.actions: List[Action] = [Action.from_dict(a) for a in load_actions()]

        # Shared output queue for all runners
        self.output_queue: "queue.Queue[str]" = queue.Queue()

        # Layout
        self._build_ui()
        self._setup_keyboard_shortcuts()
        self.after(60, self._drain_output)

        # Force initial update
        self.update_idletasks()

    def _setup_keyboard_shortcuts(self):
        """Set up keyboard shortcuts for common actions"""
        # Detect platform for modifier key
        modifier = "Command" if platform.system() == "Darwin" else "Control"

        # Cmd/Ctrl+S to save all
        self.bind(f"<{modifier}-s>", lambda e: self.save_all())
        # Cmd/Ctrl+N to add new action
        self.bind(f"<{modifier}-n>", lambda e: self.add_action())
        # Cmd/Ctrl+W to close
        self.bind(f"<{modifier}-w>", lambda e: self.quit())

    def _build_ui(self):
        # Toolbar
        toolbar = ttk.Frame(self, padding=(8,6))
        toolbar.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(toolbar, text="CodeDrawer • Quick buttons for your terminal").pack(side=tk.LEFT)

        ttk.Button(toolbar, text="＋ Add action", command=self.add_action).pack(side=tk.RIGHT)
        ttk.Button(toolbar, text="Save all", command=self.save_all).pack(side=tk.RIGHT, padx=(0,8))
        ttk.Button(toolbar, text="Open config", command=self.open_config).pack(side=tk.RIGHT, padx=(0,8))

        # Body: actions list + console
        body = ttk.Panedwindow(self, orient=tk.VERTICAL)
        body.pack(fill=tk.BOTH, expand=True)

        # Actions area (scrollable)
        self.actions_container = ttk.Frame(body)
        body.add(self.actions_container, weight=3)

        self._make_actions_scroll()
        self._render_actions()

        # Console
        console_frame = ttk.Frame(body)
        body.add(console_frame, weight=2)

        console_toolbar = ttk.Frame(console_frame)
        console_toolbar.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(console_toolbar, text="Console Output").pack(side=tk.LEFT)
        ttk.Button(console_toolbar, text="Clear", command=self.clear_console).pack(side=tk.RIGHT)

        self.console = ScrolledText(console_frame, height=12, wrap="word")
        self.console.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.console.insert("end", "Ready. Click a Run button to execute your command.\n")
        self.console.configure(state=tk.DISABLED)

    def _make_actions_scroll(self):
        # Create a canvas+scrollbar to allow many actions
        self.scroll_canvas = tk.Canvas(self.actions_container, highlightthickness=0)
        self.scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb = ttk.Scrollbar(self.actions_container, orient="vertical", command=self.scroll_canvas.yview)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.scroll_canvas.configure(yscrollcommand=vsb.set)

        self.scroll_frame = ttk.Frame(self.scroll_canvas)
        self.scroll_window = self.scroll_canvas.create_window((0,0), window=self.scroll_frame, anchor="nw")

        def _on_configure(event):
            self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))
            # Keep width in sync so child frames stretch properly
            self.scroll_canvas.itemconfig(self.scroll_window, width=event.width)

        self.scroll_frame.bind("<Configure>", _on_configure)

    def _render_actions(self):
        # Clear current rows
        for child in self.scroll_frame.winfo_children():
            child.destroy()

        print(f"[DEBUG] Rendering {len(self.actions)} actions")  # Debug output
        for idx, action in enumerate(self.actions):
            print(f"[DEBUG] Creating row {idx}: {action.label}")  # Debug output
            try:
                row = ActionRow(
                    self.scroll_frame,
                    action,
                    on_update=self._on_action_update,
                    on_delete=self._on_action_delete,
                    on_duplicate=self._on_action_duplicate,
                    output_queue=self.output_queue,
                    relief=tk.GROOVE,
                    padding=6,
                )
                row.pack(fill=tk.X, padx=8, pady=6)
                # Force update to get geometry
                row.update_idletasks()
                print(f"[DEBUG] Row {idx} created successfully - size: {row.winfo_width()}x{row.winfo_height()}")  # Debug output
            except Exception as e:
                print(f"[DEBUG] Error creating row {idx}: {e}")  # Debug output
                import traceback
                traceback.print_exc()

    # Callbacks from rows
    def _on_action_update(self, row: ActionRow, reload_from_disk: bool = False):
        if reload_from_disk:
            # Reload file and rehydrate this action by label match
            disk_actions = [Action.from_dict(a) for a in load_actions()]
            # Try to match by label; fallback to first with same index
            try:
                match = next(a for a in disk_actions if a.label == row.action.label)
            except StopIteration:
                # fallback: do nothing if not found
                return
            row.action = match
            row.label_var.set(match.label)
            row.cmd_text.delete("1.0", "end")
            row.cmd_text.insert("1.0", match.command)
            row.cwd_var.set(match.cwd)
            row.shell_var.set(match.shell)
            return

        # Update in-memory list and persist all to disk
        for i, a in enumerate(self.actions):
            if a is row.action:
                self.actions[i] = row.action
                break
        save_actions([a.to_dict() for a in self.actions])

    def _on_action_delete(self, row: ActionRow):
        self.actions.remove(row.action)
        save_actions([a.to_dict() for a in self.actions])
        self._render_actions()

    def _on_action_duplicate(self, row: ActionRow):
        # Create a copy of the action
        duplicated = Action(
            label=f"{row.action.label} (copy)",
            command=row.action.command,
            cwd=row.action.cwd,
            shell=row.action.shell
        )
        # Insert after the current action
        idx = self.actions.index(row.action)
        self.actions.insert(idx + 1, duplicated)
        save_actions([a.to_dict() for a in self.actions])
        self._render_actions()

    def add_action(self):
        new = Action(label="New Action", command="echo Replace this with your command")
        self.actions.append(new)
        self._render_actions()
        save_actions([a.to_dict() for a in self.actions])

    def save_all(self):
        # Collect the latest from all visible rows before saving
        for child in self.scroll_frame.winfo_children():
            if isinstance(child, ActionRow):
                child.save()
        save_actions([a.to_dict() for a in self.actions])
        messagebox.showinfo(APP_TITLE, "Saved actions to actions.json")

    def open_config(self):
        # Open the config file in the default editor
        path = str(CONFIG_FILE)
        system = platform.system()
        try:
            if system == "Darwin":
                subprocess.Popen(["open", path])
            elif system == "Windows":
                os.startfile(path)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"Could not open file: {e}")

    def clear_console(self):
        self.console.configure(state=tk.NORMAL)
        self.console.delete("1.0", "end")
        self.console.configure(state=tk.DISABLED)

    def _drain_output(self):
        try:
            while True:
                line = self.output_queue.get_nowait()
                self.console.configure(state=tk.NORMAL)
                self.console.insert("end", line)
                self.console.see("end")
                self.console.configure(state=tk.DISABLED)
        except queue.Empty:
            pass
        finally:
            self.after(60, self._drain_output)


def main():
    ensure_config_exists()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
