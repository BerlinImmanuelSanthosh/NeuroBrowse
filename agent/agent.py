import json
import re
from groq import Groq
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import os
import time
from urllib.parse import quote_plus

load_dotenv()

SYSTEM_PROMPT = """You are an autonomous browser agent controlling a real Chromium browser via Playwright.

You will receive the current page state and must decide the next action.
Respond ONLY with a valid JSON object — no markdown, no explanation, nothing else.

JSON format:
{
  "thought": "what I see and what I should do next",
  "action": "navigate | google_search | youtube_search | youtube_play | click | fill | press | extract | scroll | wait | summarize | done",
  "params": {
    "url": "full URL starting with https:// (for navigate)",
    "query": "search query text (for google_search, youtube_search, youtube_play)",
    "selector": "CSS selector OR visible button/link text (for click/fill)",
    "value": "text to type (for fill)",
    "key": "Enter or Tab or Space (for press)",
    "description": "what to extract (for extract/summarize)",
    "result": "final answer to show user (for done)"
  },
  "log": "one line human description of this step"
}

ACTION GUIDE — use these EXACTLY:
- navigate: go to any URL directly. Always use full https:// URL
- google_search: search Google for anything. Use params.query. This is ALWAYS faster than navigating to google.com
- youtube_search: search YouTube for a video. Use params.query
- youtube_play: search YouTube AND click the first video. Use params.query
- click: click a button or link by its visible text or CSS selector
- fill: type into an input field by placeholder, name, or aria-label
- press: press keyboard key (Enter, Tab, Space, ArrowDown)
- extract: pull specific data from page content
- scroll: scroll down the page
- wait: pause 2 seconds for page to load
- summarize: summarize the current page
- done: task is complete. Put final result in params.result

DECISION RULES:
- User wants to search Google → use google_search action, NOT navigate + fill + press
- User wants YouTube video → use youtube_play action
- User wants to go to a website → use navigate
- User wants info from a page → use extract or summarize
- After navigate, always wait 1 step before trying to interact
- If page says "Before you continue" or cookie consent → click "Accept all" or "I agree"
- If stuck on same step twice → try a completely different approach
- Max 20 steps — be efficient, don't repeat actions"""


class BrowserAgent:
    def __init__(self, log_callback=None):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.log_callback = log_callback
        self.page = None
        self.browser = None
        self.playwright = None
        self.action_history = []
        self.step_count = 0
        self.max_steps = 20
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def log(self, message: str, level: str = "info"):
        if self.log_callback:
            self.log_callback(message, level)

    def get_page_content(self) -> str:
        if not self.page:
            return "No page loaded"
        try:
            try:
                self.page.wait_for_load_state("domcontentloaded", timeout=5000)
            except:
                pass

            content = self.page.content()
            soup = BeautifulSoup(content, "lxml")

            for tag in soup(["script", "style", "noscript", "svg", "path"]):
                tag.decompose()

            elements = []

            title = soup.find("title")
            if title:
                elements.append(f"TITLE: {title.get_text(strip=True)}")

            elements.append(f"URL: {self.get_current_url()}")

            for h in soup.find_all(["h1", "h2", "h3"])[:6]:
                text = h.get_text(strip=True)
                if text and len(text) > 2:
                    elements.append(f"HEADING: {text}")

            inputs = soup.find_all(["input", "textarea"])[:8]
            for inp in inputs:
                inp_type = inp.get("type", "text")
                if inp_type in ("hidden", "submit", "checkbox", "radio"):
                    continue
                placeholder = inp.get("placeholder", "")
                name = inp.get("name", "")
                aria = inp.get("aria-label", "")
                elements.append(f"INPUT: name='{name}' placeholder='{placeholder}' aria='{aria}' type={inp_type}")

            buttons = soup.find_all("button")[:10]
            for btn in buttons:
                text = btn.get_text(strip=True)
                if text and len(text) > 1:
                    elements.append(f"BUTTON: '{text}'")

            links = soup.find_all("a", href=True)[:12]
            for link in links:
                text = link.get_text(strip=True)
                href = link.get("href", "")
                if text and len(text) > 1:
                    elements.append(f"LINK: '{text}' -> {href[:80]}")

            body = soup.find("body")
            if body:
                text = body.get_text(separator=" ", strip=True)
                text = re.sub(r'\s+', ' ', text)[:700]
                elements.append(f"PAGE TEXT: {text}")

            return "\n".join(elements)
        except Exception as e:
            return f"Error reading page: {e}"

    def get_current_url(self) -> str:
        try:
            return self.page.url if self.page else "none"
        except:
            return "none"

    def decide_action(self, task: str, memories: list = []) -> dict:
        memory_context = ""
        if memories:
            memory_context = "\nSIMILAR PAST TASKS:\n"
            for m in memories[:2]:
                memory_context += f"- Task: {m['task']} | Result: {m['result']}\n"

        history_text = ""
        if self.action_history:
            history_text = "\nACTIONS SO FAR:\n"
            for i, a in enumerate(self.action_history[-6:]):
                history_text += f"  {i+1}. [{a.get('action','?')}] {a.get('log', '')}\n"

        user_content = f"""TASK: {task}
CURRENT URL: {self.get_current_url()}
STEP: {self.step_count + 1}/{self.max_steps}
{memory_context}{history_text}
PAGE STATE:
{self.get_page_content()}

Respond with ONLY a JSON object. No markdown."""

        try:
            response = self.client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_content}
                ],
                temperature=0.1,
                max_tokens=500
            )

            raw = response.choices[0].message.content.strip()
            raw = re.sub(r"```json|```", "", raw).strip()

            try:
                return json.loads(raw)
            except:
                match = re.search(r"\{.*\}", raw, re.DOTALL)
                if match:
                    return json.loads(match.group())
                return {"action": "wait", "params": {}, "log": "Retrying after parse error"}

        except Exception as e:
            return {"action": "done", "params": {"result": f"LLM error: {str(e)}"}, "log": "LLM error"}

    # ── Specialized action handlers ──────────────────────────────────────────

    def action_google_search(self, query: str):
        """Navigate directly to Google search results URL — skips the form entirely."""
        encoded = quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}"
        self.log(f"🔍 Google search: {query}", "action")
        self.page.goto(url, timeout=20000, wait_until="domcontentloaded")
        self.page.wait_for_timeout(2000)

    def action_youtube_search(self, query: str):
        """Navigate directly to YouTube search results URL."""
        encoded = quote_plus(query)
        url = f"https://www.youtube.com/results?search_query={encoded}"
        self.log(f"🎬 YouTube search: {query}", "action")
        self.page.goto(url, timeout=20000, wait_until="domcontentloaded")
        self.page.wait_for_timeout(2500)

    def action_youtube_play(self, query: str):
        """Search YouTube and click the first video result."""
        self.action_youtube_search(query)
        self.log(f"▶ Clicking first video result...", "action")
        try:
            # Try multiple selectors for the first video
            selectors = [
                "ytd-video-renderer a#video-title",
                "a#video-title",
                "ytd-rich-item-renderer a#video-title-link",
                "#contents ytd-video-renderer:first-child a",
            ]
            clicked = False
            for sel in selectors:
                try:
                    el = self.page.locator(sel).first
                    el.wait_for(timeout=4000)
                    el.click()
                    clicked = True
                    break
                except:
                    continue

            if not clicked:
                # Last resort: click first thumbnail
                self.page.locator("ytd-thumbnail a").first.click(timeout=4000)

            self.page.wait_for_timeout(3000)
        except Exception as e:
            self.log(f"⚠ Could not click video: {e}", "warning")

    def safe_click(self, selector: str) -> bool:
        strategies = [
            lambda: self.page.get_by_text(selector, exact=False).first.click(timeout=4000),
            lambda: self.page.get_by_role("button", name=selector).click(timeout=3000),
            lambda: self.page.get_by_role("link", name=selector).click(timeout=3000),
            lambda: self.page.locator(selector).first.click(timeout=3000),
            lambda: self.page.locator(f"[aria-label*='{selector}']").first.click(timeout=3000),
            lambda: self.page.locator(f"text={selector}").first.click(timeout=3000),
        ]
        for s in strategies:
            try:
                s()
                return True
            except:
                continue
        return False

    def safe_fill(self, selector: str, value: str) -> bool:
        strategies = [
            lambda: self.page.get_by_placeholder(selector, exact=False).first.fill(value, timeout=4000),
            lambda: self.page.get_by_label(selector, exact=False).first.fill(value, timeout=3000),
            lambda: self.page.locator(f"input[name='{selector}']").first.fill(value, timeout=3000),
            lambda: self.page.locator(f"input[aria-label*='{selector}']").first.fill(value, timeout=3000),
            lambda: self.page.locator(f"textarea[name='{selector}']").first.fill(value, timeout=3000),
            lambda: self.page.locator(f"input[placeholder*='{selector}']").first.fill(value, timeout=3000),
            lambda: self.page.locator(selector).first.fill(value, timeout=3000),
            lambda: self.page.locator("input:visible").first.fill(value, timeout=3000),
        ]
        for s in strategies:
            try:
                s()
                return True
            except:
                continue
        return False

    # ── Main action executor ─────────────────────────────────────────────────

    def execute_action(self, action_data: dict) -> bool:
        """Returns True to continue, False to stop."""
        action = action_data.get("action", "wait")
        params = action_data.get("params", {})

        try:
            if action == "navigate":
                url = params.get("url", "").strip()
                if not url:
                    return True
                if not url.startswith("http"):
                    url = "https://" + url
                self.log(f"🌐 Navigating to {url}", "action")
                try:
                    self.page.goto(url, timeout=20000, wait_until="domcontentloaded")
                except:
                    self.log("⚠ Slow load, continuing...", "warning")
                self.page.wait_for_timeout(2000)

            elif action == "google_search":
                self.action_google_search(params.get("query", ""))

            elif action == "youtube_search":
                self.action_youtube_search(params.get("query", ""))

            elif action == "youtube_play":
                self.action_youtube_play(params.get("query", ""))

            elif action == "click":
                selector = params.get("selector", "")
                self.log(f"🖱️ Clicking: {selector}", "action")
                success = self.safe_click(selector)
                if not success:
                    self.log(f"⚠ Could not click '{selector}'", "warning")
                self.page.wait_for_timeout(2000)

            elif action == "fill":
                selector = params.get("selector", "")
                value = params.get("value", "")
                self.log(f"⌨️ Filling '{selector}' → '{value}'", "action")
                success = self.safe_fill(selector, value)
                if not success:
                    self.log(f"⚠ Could not fill '{selector}'", "warning")
                self.page.wait_for_timeout(800)

            elif action == "press":
                key = params.get("key", "Enter")
                self.log(f"⌨️ Pressing {key}", "action")
                self.page.keyboard.press(key)
                self.page.wait_for_timeout(2500)

            elif action == "scroll":
                self.log("📜 Scrolling down", "action")
                self.page.mouse.wheel(0, 600)
                self.page.wait_for_timeout(1500)

            elif action == "wait":
                self.log("⏳ Waiting for page...", "info")
                self.page.wait_for_timeout(2000)

            elif action in ("extract", "summarize"):
                self.log(f"📋 {params.get('description', 'Extracting content')}", "action")

            elif action == "done":
                return False

        except Exception as e:
            self.log(f"⚠ Step error: {str(e)[:100]}", "warning")

        return True

    # ── Stuck detection ──────────────────────────────────────────────────────

    def is_stuck(self) -> bool:
        if len(self.action_history) < 4:
            return False
        last4_actions = [a.get("action") for a in self.action_history[-4:]]
        last4_logs = [a.get("log", "") for a in self.action_history[-4:]]
        # Same action 4 times
        if len(set(last4_actions)) == 1:
            return True
        # Same log message repeating
        if len(set(last4_logs)) == 1:
            return True
        return False

    # ── Main run loop ────────────────────────────────────────────────────────

    def run_task(self, task: str, memories: list = []) -> tuple:
        self.action_history = []
        self.step_count = 0
        self._cancelled = False

        self.log(f"🤖 Starting: {task}", "start")

        while self.step_count < self.max_steps:
            if self._cancelled:
                self.log("🛑 Cancelled.", "warning")
                return self.action_history, "Cancelled by user."

            self.step_count += 1
            self.log(f"💭 Thinking... (step {self.step_count}/{self.max_steps})", "think")

            action_data = self.decide_action(task, memories)
            thought = action_data.get("thought", "")
            log_msg = action_data.get("log", action_data.get("action", ""))

            if thought:
                self.log(f"💡 {thought}", "thought")
            self.log(f"▶ {log_msg}", "step")

            self.action_history.append(action_data)

            if self.is_stuck():
                self.log("⚠ Agent is stuck in a loop — stopping task.", "warning")
                return self.action_history, "Agent got stuck. Try rephrasing your task."

            should_continue = self.execute_action(action_data)

            if not should_continue or action_data.get("action") == "done":
                result = action_data.get("params", {}).get("result", "Task completed.")
                self.log(f"✅ {result}", "success")
                return self.action_history, result

        result = "Reached maximum steps."
        self.log(f"⏹️ {result}", "warning")
        return self.action_history, result