# desktop-control-mcp

Let any AI agent **control your Windows mouse, keyboard, and see your screen** via the **Model Context Protocol (MCP)** — fast, lightweight, and with **no external API keys required**. Your AI client (Antigravity, Claude Code, Codex, Cursor, etc.) provides the model, and this server provides the eyes and hands.

Inspired by **OpenAI Skydive** and **Freefall**, designed specifically to reduce the slow `screenshot → read → click → screenshot` loop.

## How It Works

1. **You ask (by text or voice):** Tell your AI agent what you want done on your PC — **compatible with voice mode**, so you can speak instructions while it works without closing or switching away from the window your agent is using.
2. **See the screen:** The agent captures a lightweight JPEG screenshot (optionally with a `0–1000` coordinate grid via `screenshot_with_grid`).
3. **Act fast:** The agent uses your **mouse** (click, move, drag, scroll), **keyboard** (type, paste, hotkeys), or **window controls** (`focus_window`, `list_windows`), preferring shortcuts and composite actions like `click_and_paste` to save turns.
4. **Verify in one call:** Setting `screenshot_after=True` returns an updated screenshot right after the action—cutting extra round-trips.

> **Tip:** The fastest way for your agent to find and open any app or file on Windows is pressing the **`Win`** key (`press_hotkey(["win"])`), typing the name, and pressing **`Enter`**. For apps that are *already open*, `list_windows()` returns their titles so you can jump straight to them with `focus_window()`.
>
> **Speed Tip:** In long chats with many screenshots, ask your agent to delegate visual UI tasks to a **fresh sub-agent** (clean context) so it doesn't reprocess old screenshots on every turn.
>
> **Playbook Tip (Zero-Screenshot Repeatable Workflows):** Have your agent keep a local `.md` playbook file where it writes down everything it learns — keyboard shortcuts, exact coordinates for repetitive buttons, popups to close/dismiss, and the final step-by-step order (even if you teach the steps out of order first). Give it tips when you know a faster way. Once saved, the agent can run well-known routines with fewer (or even zero) screenshots and keeps all that knowledge even after resetting its context window. **Important:** When unsure about the screen state or working near anything sensitive, the agent should still take a screenshot to verify — the goal is reliability and speed, not blindly skipping checks.

## Features

- **Fast, lightweight screenshots**: JPEG compression (`quality=80`), automatic resizing (`max_width=1280`), and auto-cleanup (`MAX_SCREENSHOTS=50`).
- **Normalized coordinates**: Pass `normalized=True` using `0–1000` or `0.0–1.0` coordinates to avoid DPI and resolution mismatches.
- **0–1000 coordinate grid**: `screenshot_with_grid` overlays a reference grid for accurate first-try clicks.
- **Composite actions**:
  - `click_and_paste(x, y, text, press_enter=False, ...)`
  - `wait_and_screenshot(seconds=1.0, ...)`
  - `open_files_in_dialog(folder_path, filenames, ...)`
- **Optional `screenshot_after=True`** on action tools to cut extra round-trips.
- **Safety built in**:
  - `pyautogui.FAILSAFE = True` (slam mouse to a screen corner to abort).
  - `set_dry_run(enabled: bool)` toggle.

## Quick Setup (Copy & Paste into Your AI Agent)

Just copy and paste this prompt into **Antigravity**, **Claude Code**, **Codex**, or **Cursor**:

```text
Install and configure the `desktop-control` MCP server from this repo for me (Windows).
1. Create/activate a Python virtual environment if needed and run `pip install -r requirements.txt`.
2. Verify `server.py` has no syntax errors with `python -m py_compile server.py`.
3. Register `server.py` in my current agent's MCP config using the absolute path (and adjust anything needed if my setup requires a specific format).
4. Tell me when it's ready so I can reload/restart the MCP.
```

### Recommended Helper per Agent

| Agent | Best Way to Install / Manage MCP |
| --- | --- |
| **Antigravity** | Run with **`/mcp-app-development`** (built-in skill) |
| **Claude Code** | `claude mcp add` (use `/mcp` in session to verify) |
| **OpenAI Codex** | `codex mcp add` (use `/mcp` in session to verify) |
| **Cursor** | **Settings → Tools & MCP → + Add New MCP Server** (`~/.cursor/mcp.json`) |

## Requirements

- Windows (uses `pygetwindow` for window management)
- Python 3.10+

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/desktop-control-mcp.git
cd desktop-control-mcp
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Agent Configuration

Replace `C:/path/to/desktop-control-mcp/server.py` with the absolute path to your cloned `server.py`.

### Antigravity / Cursor / Claude Desktop (JSON)

```json
{
  "mcpServers": {
    "desktop-control": {
      "command": "python",
      "args": ["C:/path/to/desktop-control-mcp/server.py"]
    }
  }
}
```

### Claude Code (CLI)

```bash
claude mcp add desktop-control -- python C:/path/to/desktop-control-mcp/server.py
```

### OpenAI Codex (`~/.codex/config.toml`)

```toml
[mcp_servers.desktop-control]
command = "python"
args = ["C:/path/to/desktop-control-mcp/server.py"]
```

## Tools Included

| Tool | Description |
| --- | --- |
| `take_screenshot` | Capture screen (JPEG/PNG, optional resize) |
| `screenshot_with_grid` | Capture screen with a `0–1000` coordinate grid |
| `wait_and_screenshot` | Wait N seconds, then capture |
| `get_screen_size` | Get primary screen width & height |
| `mouse_click` | Click at `(x, y)` (supports `normalized` & `screenshot_after`) |
| `move_mouse` | Move cursor to `(x, y)` |
| `mouse_drag` | Drag from `(x1, y1)` to `(x2, y2)` |
| `scroll` | Scroll vertically (optionally at `(x, y)`) |
| `type_text` | Type text via keyboard |
| `paste_text` | Paste text via clipboard (`Ctrl+V`, Unicode-safe) |
| `click_and_paste` | Click, paste text, and optionally press Enter |
| `press_hotkey` | Press a key or shortcut (e.g. `["ctrl", "t"]`) |
| `list_windows` | List open window titles |
| `focus_window` | Focus and maximize the first matching window |
| `open_files_in_dialog` | Navigate and select quoted files in Windows Open dialog |
| `set_dry_run` | Toggle dry-run safety mode |

## License

MIT
