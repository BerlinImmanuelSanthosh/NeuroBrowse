# Browser Agent — Autonomous AI Browser Automation

An AI-powered browser agent with a PyQt6 desktop UI. The agent uses Groq (LLaMA3-70B) as its brain, Playwright to control a real browser, and ChromaDB for memory across sessions.

---

## Features

- Real-time browser automation (you watch it happen live)
- Summarize websites, extract tables, fill forms
- Memory system — remembers past tasks
- Clean dark UI with live agent logs

---

## Setup

### 1. Clone / download the project

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Install Playwright browsers
```bash
playwright install chromium
```

### 5. Add your Groq API key
Open `.env` and replace the placeholder:
```
GROQ_API_KEY=your_actual_key_here
```

### 6. Run
```bash
python main.py
```

---

## Usage

1. Type a task in the input box (or click a quick task from the sidebar)
2. Press **RUN** or hit Enter
3. A Chromium browser window opens on the right — watch the agent work
4. Results appear in the Result panel
5. All tasks are saved to memory for future reference

---

## Example Tasks

- `Summarize https://news.ycombinator.com`
- `Go to Wikipedia and summarize the article on Machine Learning`
- `Go to https://github.com/trending and list the top 5 trending repos`
- `Search Google for latest AI news and summarize the results`
- `Go to https://quotes.toscrape.com and extract 5 quotes`

---

## Project Structure

```
browser_agent/
├── main.py              # Entry point
├── requirements.txt
├── .env                 # Your API key goes here
├── agent/
│   ├── agent.py         # LLM brain + action executor
│   └── worker.py        # QThread wrapper for async execution
├── ui/
│   └── main_window.py   # PyQt6 UI
└── memory/
    └── memory.py        # ChromaDB memory system
```

---

## Tech Stack

| Component | Library |
|-----------|---------|
| UI | PyQt6 |
| Browser Control | Playwright |
| LLM | Groq (LLaMA3-70B) |
| Memory | ChromaDB |
| HTML Parsing | BeautifulSoup4 |
