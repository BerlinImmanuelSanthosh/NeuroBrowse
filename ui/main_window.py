import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLineEdit, QLabel, QFrame,
    QListWidget, QListWidgetItem, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent.worker import AgentWorker

try:
    from memory.memory import AgentMemory
    MEMORY_AVAILABLE = True
except Exception as e:
    print(f"Memory not available: {e}")
    MEMORY_AVAILABLE = False

DARK_BG    = "#0d0f14"
PANEL_BG   = "#12151c"
CARD_BG    = "#1a1e28"
BORDER     = "#252a38"
ACCENT     = "#4f8ef7"
SUCCESS    = "#00c9a7"
WARNING    = "#f9ca24"
ERROR      = "#ff6b6b"
TEXT       = "#e8ecf4"
TEXT_DIM   = "#8892a4"
TEXT_BRIGHT= "#ffffff"

STYLESHEET = f"""
QMainWindow {{ background-color: {DARK_BG}; }}
QWidget {{ background-color: {DARK_BG}; color: {TEXT}; font-family: 'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace; font-size: 13px; }}
QFrame#sidebar {{ background-color: {PANEL_BG}; border-right: 1px solid {BORDER}; }}
QFrame#main_panel {{ background-color: {DARK_BG}; }}
QLabel#title {{ color: {TEXT_BRIGHT}; font-size: 20px; font-weight: bold; padding: 4px 0px; }}
QLabel#subtitle {{ color: {TEXT_DIM}; font-size: 11px; letter-spacing: 2px; }}
QLabel#section_label {{ color: {TEXT_DIM}; font-size: 10px; letter-spacing: 2px; font-weight: bold; padding: 8px 0 4px 0; }}
QLineEdit#task_input {{
    background-color: {CARD_BG}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 12px 16px; color: {TEXT_BRIGHT}; font-size: 13px;
}}
QLineEdit#task_input:focus {{ border: 1px solid {ACCENT}; }}
QPushButton#run_btn {{
    background-color: {ACCENT}; color: white; border: none; border-radius: 8px;
    padding: 12px 20px; font-size: 13px; font-weight: bold; letter-spacing: 1px;
}}
QPushButton#run_btn:hover {{ background-color: #5f9fff; }}
QPushButton#run_btn:disabled {{ background-color: #2a3048; color: {TEXT_DIM}; }}
QPushButton#cancel_btn {{
    background-color: transparent; color: {ERROR}; border: 1px solid {ERROR};
    border-radius: 8px; padding: 12px 16px; font-size: 12px; font-weight: bold;
}}
QPushButton#cancel_btn:hover {{ background-color: #2a1020; }}
QPushButton#cancel_btn:disabled {{ color: {TEXT_DIM}; border-color: {BORDER}; }}
QPushButton#close_browser_btn {{
    background-color: transparent; color: {TEXT_DIM}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 6px 12px; font-size: 11px;
}}
QPushButton#close_browser_btn:hover {{ background-color: {CARD_BG}; color: {TEXT}; border-color: {TEXT_DIM}; }}
QPushButton#clear_btn {{
    background-color: transparent; color: {TEXT_DIM}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 8px 16px; font-size: 11px;
}}
QPushButton#clear_btn:hover {{ background-color: {CARD_BG}; color: {TEXT}; }}
QTextEdit#log_panel {{
    background-color: {CARD_BG}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 12px; color: {TEXT}; font-size: 12px;
}}
QTextEdit#result_panel {{
    background-color: {CARD_BG}; border: 1px solid {SUCCESS}; border-radius: 8px;
    padding: 12px; color: {TEXT}; font-size: 12px;
}}
QListWidget#history_list {{ background-color: transparent; border: none; font-size: 11px; }}
QListWidget#history_list::item {{
    background-color: {CARD_BG}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 8px; margin: 2px 0; color: {TEXT_DIM};
}}
QListWidget#history_list::item:hover {{ background-color: #1f2535; color: {TEXT}; border-color: {ACCENT}; }}
QScrollBar:vertical {{ background: {PANEL_BG}; width: 6px; border-radius: 3px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 20px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QFrame#status_bar {{ background-color: {PANEL_BG}; border-top: 1px solid {BORDER}; max-height: 32px; }}
QLabel#status_text {{ color: {TEXT_DIM}; font-size: 11px; padding: 0 16px; }}
QPushButton#quick_btn {{
    background-color: {CARD_BG}; color: {TEXT_DIM}; border: 1px solid {BORDER};
    border-radius: 6px; padding: 6px 10px; font-size: 10px; text-align: left;
}}
QPushButton#quick_btn:hover {{ background-color: #1f2535; color: {TEXT}; border-color: {ACCENT}; }}
"""

QUICK_TASKS = [
    "Go to YouTube and play a lo-fi music video",
    "Search Google for latest AI news and summarize",
    "Go to https://github.com/trending and list top 5 repos",
    "Summarize https://news.ycombinator.com",
    "Go to Wikipedia and summarize Machine Learning",
]

LOG_COLORS = {
    "start":   ("#4f8ef7", "▶"),
    "think":   ("#8892a4", "◌"),
    "thought": ("#7c5ce8", "💡"),
    "action":  ("#f9ca24", "→"),
    "step":    ("#e8ecf4", "•"),
    "success": ("#00c9a7", "✓"),
    "warning": ("#f9ca24", "⚠"),
    "error":   ("#ff6b6b", "✗"),
    "info":    ("#8892a4", "·"),
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.browser_active = False
        self._last_task = ""
        self.memory = AgentMemory() if MEMORY_AVAILABLE else None
        self.setWindowTitle("Browser Agent")
        self.setMinimumSize(880, 700)
        self.resize(920, 780)
        self.setStyleSheet(STYLESHEET)
        self._build_ui()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # ── Sidebar ──────────────────────────────────────
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(16, 20, 16, 16)
        sl.setSpacing(6)

        title_label = QLabel("⬡ AGENT")
        title_label.setObjectName("title")
        subtitle_label = QLabel("BROWSER AUTOMATION")
        subtitle_label.setObjectName("subtitle")
        sl.addWidget(title_label)
        sl.addWidget(subtitle_label)

        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setStyleSheet(f"color: {BORDER}; margin: 8px 0;")
        sl.addWidget(div)

        # Close browser button in sidebar
        self.close_browser_btn = QPushButton("⏹  Close Browser")
        self.close_browser_btn.setObjectName("close_browser_btn")
        self.close_browser_btn.clicked.connect(self._close_browser)
        self.close_browser_btn.setEnabled(False)
        sl.addWidget(self.close_browser_btn)

        ql = QLabel("QUICK TASKS")
        ql.setObjectName("section_label")
        sl.addWidget(ql)

        for qt in QUICK_TASKS:
            btn = QPushButton(qt[:38] + "..." if len(qt) > 38 else qt)
            btn.setObjectName("quick_btn")
            btn.setToolTip(qt)
            btn.clicked.connect(lambda checked, t=qt: self._set_task(t))
            sl.addWidget(btn)

        hl = QLabel("HISTORY")
        hl.setObjectName("section_label")
        sl.addWidget(hl)

        self.history_list = QListWidget()
        self.history_list.setObjectName("history_list")
        self.history_list.itemClicked.connect(self._on_history_click)
        sl.addWidget(self.history_list)
        self._refresh_history()

        sl.addStretch()
        content_layout.addWidget(sidebar)

        # ── Main Panel ───────────────────────────────────
        main_panel = QFrame()
        main_panel.setObjectName("main_panel")
        ml = QVBoxLayout(main_panel)
        ml.setContentsMargins(24, 20, 24, 16)
        ml.setSpacing(12)

        task_label = QLabel("TASK")
        task_label.setObjectName("section_label")
        ml.addWidget(task_label)

        # Input row: [text input] [RUN] [CANCEL]
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.task_input = QLineEdit()
        self.task_input.setObjectName("task_input")
        self.task_input.setPlaceholderText("Tell the agent what to do...")
        self.task_input.returnPressed.connect(self._run_task)
        input_row.addWidget(self.task_input)

        self.run_btn = QPushButton("RUN")
        self.run_btn.setObjectName("run_btn")
        self.run_btn.setFixedWidth(80)
        self.run_btn.clicked.connect(self._run_task)
        input_row.addWidget(self.run_btn)

        self.cancel_btn = QPushButton("✕ CANCEL")
        self.cancel_btn.setObjectName("cancel_btn")
        self.cancel_btn.setFixedWidth(100)
        self.cancel_btn.clicked.connect(self._cancel_task)
        self.cancel_btn.setEnabled(False)
        input_row.addWidget(self.cancel_btn)

        ml.addLayout(input_row)

        # Log panel
        log_row = QHBoxLayout()
        log_lbl = QLabel("AGENT LOG")
        log_lbl.setObjectName("section_label")
        log_row.addWidget(log_lbl)
        log_row.addStretch()
        clear_btn = QPushButton("CLEAR")
        clear_btn.setObjectName("clear_btn")
        clear_btn.clicked.connect(self._clear_log)
        log_row.addWidget(clear_btn)
        ml.addLayout(log_row)

        self.log_panel = QTextEdit()
        self.log_panel.setObjectName("log_panel")
        self.log_panel.setReadOnly(True)
        self.log_panel.setMinimumHeight(280)
        ml.addWidget(self.log_panel, stretch=3)

        # Result panel
        res_lbl = QLabel("RESULT")
        res_lbl.setObjectName("section_label")
        ml.addWidget(res_lbl)

        self.result_panel = QTextEdit()
        self.result_panel.setObjectName("result_panel")
        self.result_panel.setReadOnly(True)
        self.result_panel.setMaximumHeight(130)
        self.result_panel.setPlaceholderText("Result will appear here...")
        ml.addWidget(self.result_panel)

        content_layout.addWidget(main_panel)
        root_layout.addWidget(content)

        # ── Status Bar ───────────────────────────────────
        status_bar = QFrame()
        status_bar.setObjectName("status_bar")
        sb_layout = QHBoxLayout(status_bar)
        sb_layout.setContentsMargins(0, 0, 16, 0)
        sb_layout.setSpacing(8)

        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(f"color: {TEXT_DIM}; font-size: 16px;")
        self.status_text = QLabel("Ready — type a task and press RUN")
        self.status_text.setObjectName("status_text")

        sb_layout.addWidget(self.status_dot)
        sb_layout.addWidget(self.status_text)
        sb_layout.addStretch()

        tech_label = QLabel("Groq LLaMA3.3-70B  |  Playwright  |  ChromaDB")
        tech_label.setObjectName("status_text")
        sb_layout.addWidget(tech_label)

        root_layout.addWidget(status_bar)

    # ── Helpers ──────────────────────────────────────────

    def _set_task(self, task: str):
        self.task_input.setText(task)
        self.task_input.setFocus()

    def _add_log(self, message: str, level: str = "info"):
        color, icon = LOG_COLORS.get(level, ("#8892a4", "·"))
        html = f'<span style="color:{color};">{icon} {message}</span>'
        self.log_panel.append(html)
        cursor = self.log_panel.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.log_panel.setTextCursor(cursor)

    def _clear_log(self):
        self.log_panel.clear()
        self.result_panel.clear()

    def _set_status(self, text: str, color: str = None):
        self.status_text.setText(text)
        self.status_dot.setStyleSheet(f"color: {color or TEXT_DIM}; font-size: 16px;")

    def _set_running(self, running: bool):
        self.run_btn.setEnabled(not running)
        self.cancel_btn.setEnabled(running)

    # ── Actions ──────────────────────────────────────────

    def _run_task(self):
        task = self.task_input.text().strip()
        if not task:
            QMessageBox.warning(self, "No Task", "Please enter a task first.")
            return

        memories = []
        if self.memory:
            try:
                memories = self.memory.recall_similar(task)
                if memories:
                    self._add_log(f"· Recalled {len(memories)} similar past tasks", "info")
            except Exception:
                pass

        # First task — spin up browser
        if not self.browser_active or self.worker is None or not self.worker.isRunning():
            self.worker = AgentWorker()
            self.worker.log_signal.connect(self._add_log)
            self.worker.done_signal.connect(self._on_done)
            self.worker.error_signal.connect(self._on_error)
            self.worker.set_task(task, memories)
            self.worker.start()
            self.browser_active = True
            self.close_browser_btn.setEnabled(True)
        else:
            # Browser already open — queue next task
            self.worker.set_task(task, memories)

        self._set_running(True)
        self._set_status("Running agent...", ACCENT)
        self._add_log(f"Task: {task}", "start")
        self._last_task = task
        self.task_input.clear()

    def _cancel_task(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel_current()
            self._set_status("Cancelling...", WARNING)

    def _close_browser(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        self.worker = None
        self.browser_active = False
        self.close_browser_btn.setEnabled(False)
        self._set_running(False)
        self._set_status("Browser closed", TEXT_DIM)
        self._add_log("🔴 Browser closed.", "warning")

    def _on_done(self, steps: list, result: str):
        self._set_running(False)
        self._set_status("✓ Done — browser open, type next task", SUCCESS)
        self.result_panel.setPlainText(result)

        if self.memory and self._last_task:
            try:
                self.memory.save_task(self._last_task, steps, result)
                self._refresh_history()
            except Exception as e:
                print(f"Memory save error: {e}")

    def _on_error(self, error: str):
        self._set_running(False)
        self._set_status("Error occurred", ERROR)
        self._add_log(f"Error: {error}", "error")

    def _refresh_history(self):
        if not self.memory:
            return
        self.history_list.clear()
        try:
            tasks = self.memory.get_all_tasks()[:8]
            for t in tasks:
                short = t["task"][:30] + "..." if len(t["task"]) > 30 else t["task"]
                item = QListWidgetItem(short)
                item.setData(Qt.ItemDataRole.UserRole, t["task"])
                self.history_list.addItem(item)
        except Exception:
            pass

    def _on_history_click(self, item: QListWidgetItem):
        task = item.data(Qt.ItemDataRole.UserRole)
        if task:
            self.task_input.setText(task)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Browser Agent")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
