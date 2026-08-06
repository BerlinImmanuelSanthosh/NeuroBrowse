from PyQt6.QtCore import QThread, pyqtSignal
from playwright.sync_api import sync_playwright
from agent.agent import BrowserAgent
import time
import threading


class AgentWorker(QThread):
    log_signal = pyqtSignal(str, str)
    done_signal = pyqtSignal(list, str)
    error_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._stop = False
        self._task = None
        self._memories = []
        self._task_event = threading.Event()
        self.browser = None
        self.playwright_instance = None
        self.page = None
        self.agent = None

    def set_task(self, task: str, memories: list = []):
        self._task = task
        self._memories = memories
        self._task_event.set()

    def cancel_current(self):
        """Cancel the currently running task without closing the browser."""
        if self.agent:
            self.agent.cancel()
            self.log_signal.emit("🛑 Cancelling current task...", "warning")

    def log(self, message: str, level: str = "info"):
        self.log_signal.emit(message, level)

    def run(self):
        try:
            self.playwright_instance = sync_playwright().start()

            try:
                self.browser = self.playwright_instance.chromium.launch_persistent_context(
                    user_data_dir="",
                    channel="chrome",
                    headless=False,
                    args=[
                        "--window-size=950,860",
                        "--window-position=940,20",
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                        "--ignore-certificate-errors",
                        "--ignore-ssl-errors",
                    ]
                )
            except Exception:
                # Fallback to bundled Chromium if Chrome not found
                self.log("⚠ Chrome not found, using built-in Chromium", "warning")
                browser_obj = self.playwright_instance.chromium.launch(
                    headless=False,
                    args=[
                        "--window-size=950,860",
                        "--window-position=940,20",
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                        "--ignore-certificate-errors",
                    ]
                )
                self.browser = browser_obj.new_context()

            self.page = self.browser.new_page()

            # Bypass bot detection
            self.page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            """)

            self.log("🟢 Browser ready. Waiting for tasks...", "success")

            while not self._stop:
                self._task_event.wait(timeout=0.3)

                if self._stop:
                    break

                if self._task_event.is_set():
                    self._task_event.clear()
                    task = self._task
                    memories = self._memories

                    if not task:
                        continue

                    self.agent = BrowserAgent(log_callback=self.log)
                    self.agent.page = self.page
                    self.agent.browser = self.browser
                    self.agent.playwright = self.playwright_instance

                    try:
                        steps, result = self.agent.run_task(task, memories)
                        self.done_signal.emit(steps, result)
                    except Exception as e:
                        self.error_signal.emit(str(e))

                    self.agent = None

        except Exception as e:
            self.error_signal.emit(str(e))
        finally:
            self._close()

    def _close(self):
        try:
            if self.browser:
                self.browser.close()
        except:
            pass
        try:
            if self.playwright_instance:
                self.playwright_instance.stop()
        except:
            pass

    def stop(self):
        self._stop = True
        if self.agent:
            self.agent.cancel()
        self._task_event.set()
