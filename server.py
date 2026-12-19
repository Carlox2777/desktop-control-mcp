import time
from datetime import datetime
from pathlib import Path

import pyautogui
import pygetwindow
import pyperclip
from mcp.server.mcpserver import MCPServer
from PIL import Image, ImageDraw

pyautogui.PAUSE = 0.2
pyautogui.FAILSAFE = True

mcp = MCPServer("desktop-control")

SCREENSHOT_DIR = Path.home() / "desktop-control-mcp" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
MAX_SCREENSHOTS = 50
_DRY_RUN = False


def _cleanup_screenshots(max_files: int = MAX_SCREENSHOTS) -> None:
    """Keep only the newest `max_files` screenshots in SCREENSHOT_DIR."""
    files = sorted(
        (p for p in SCREENSHOT_DIR.glob("screenshot_*") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old_file in files[max_files:]:
        try:
            old_file.unlink()
        except OSError:
            pass


def _draw_grid(img: Image.Image, step: int = 100) -> Image.Image:
    """Draw a subtle 0-1000 coordinate grid overlay on the image."""
    overlay = img.convert("RGB")
    draw = ImageDraw.Draw(overlay)
    w, h = overlay.size
    for v in range(step, 1000, step):
        gx = int(round((v / 1000.0) * w))
        gy = int(round((v / 1000.0) * h))
        draw.line([(gx, 0), (gx, h)], fill=(255, 80, 80), width=1)
        draw.line([(0, gy), (w, gy)], fill=(255, 80, 80), width=1)
        draw.text((gx + 3, 4), str(v), fill=(255, 255, 0))
        draw.text((4, gy + 3), str(v), fill=(255, 255, 0))
    return overlay


def _save_screenshot(
    max_width: int = 1280,
    format: str = "jpeg",
    quality: int = 80,
    grid: bool = False,
) -> str:
    """Capture, optionally resize, draw 0-1000 grid, compress, clean up old files, and return path."""
    fmt = format.lower().strip()
    is_jpeg = fmt in ("jpeg", "jpg")
    ext = "jpg" if is_jpeg else "png"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    out_path = SCREENSHOT_DIR / f"screenshot_{timestamp}.{ext}"

    img = pyautogui.screenshot()
    if max_width and max_width > 0 and img.width > max_width:
        ratio = max_width / img.width
        new_height = max(1, int(round(img.height * ratio)))
        resample = getattr(Image, "Resampling", Image).LANCZOS
        img = img.resize((max_width, new_height), resample)

    if grid:
        img = _draw_grid(img)

    if is_jpeg:
        img.convert("RGB").save(out_path, format="JPEG", quality=quality, optimize=True)
    else:
        img.save(out_path, format="PNG")

    _cleanup_screenshots()
    return str(out_path)


def _to_screen_xy(x: float, y: float, normalized: bool = False) -> tuple[int, int]:
    """Convert raw or normalized (0.0-1.0 or 0-1000) coordinates to screen pixels."""
    size = pyautogui.size()
    if not normalized:
        return int(round(x)), int(round(y))

    if 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0:
        px = int(round(x * size.width))
        py = int(round(y * size.height))
    else:
        px = int(round((x / 1000.0) * size.width))
        py = int(round((y / 1000.0) * size.height))

    px = max(0, min(size.width - 1, px))
    py = max(0, min(size.height - 1, py))
    return px, py


def _maybe_screenshot(screenshot_after: bool, delay_ms: int) -> str:
    """Optionally wait `delay_ms` and append a screenshot path suffix."""
    if not screenshot_after:
        return ""
    if delay_ms > 0:
        time.sleep(delay_ms / 1000.0)
    path = _save_screenshot()
    return f" | screenshot: {path}"


@mcp.tool()
def set_dry_run(enabled: bool) -> str:
    """Enable or disable dry-run mode (Freefall-style safety preview without clicking)."""
    global _DRY_RUN
    _DRY_RUN = enabled
    return f"Dry-run mode is now {'ON' if _DRY_RUN else 'OFF'}"


@mcp.tool()
def screenshot_with_grid(
    max_width: int = 1280,
    format: str = "jpeg",
    quality: int = 80,
) -> str:
    """Take a screenshot with a 0-1000 coordinate grid overlay for accurate normalized clicking."""
    return _save_screenshot(max_width=max_width, format=format, quality=quality, grid=True)


@mcp.tool()
def take_screenshot(
    max_width: int = 1280,
    format: str = "jpeg",
    quality: int = 80,
) -> str:
    """Take a screenshot, resize if wider than max_width, save as JPEG (fast/light) or PNG, and return the file path."""
    return _save_screenshot(max_width=max_width, format=format, quality=quality)


@mcp.tool()
def get_screen_size() -> dict[str, int]:
    """Return the width and height of the primary screen in pixels."""
    size = pyautogui.size()
    return {"width": size.width, "height": size.height}


@mcp.tool()
def mouse_click(
    x: float,
    y: float,
    button: str = "left",
    normalized: bool = False,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Move the cursor to (x, y) and click ('left', 'right', or 'middle'). Supports normalized coords (0-1000 or 0.0-1.0)."""
    px, py = _to_screen_xy(x, y, normalized)
    pyautogui.click(x=px, y=py, button=button)
    return f"Clicked {button} at ({px}, {py})" + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def type_text(
    text: str,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Type text using the keyboard."""
    pyautogui.write(text, interval=0.02)
    return f"Typed {len(text)} characters" + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def press_hotkey(
    keys: list[str],
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Press a keyboard shortcut or key combination (e.g. ['ctrl', 'c'] or ['win'])."""
    if not keys:
        return "No keys provided"
    if len(keys) == 1:
        pyautogui.press(keys[0])
    else:
        pyautogui.hotkey(*keys)
    return f"Pressed: {' + '.join(keys)}" + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def list_windows() -> list[str]:
    """Return non-empty titles of all open windows."""
    return [t for t in pygetwindow.getAllTitles() if t and t.strip()]


@mcp.tool()
def focus_window(
    title_contains: str,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Bring the first window whose title contains the given text to the foreground and maximize it."""
    wins = pygetwindow.getWindowsWithTitle(title_contains)
    if not wins:
        return "not found"
    w = wins[0]
    if w.isMinimized:
        w.restore()
    try:
        w.activate()
    except Exception:
        pyautogui.press("alt")
        w.activate()
    w.maximize()
    return w.title + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def paste_text(
    text: str,
    press_enter: bool = False,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Copy text to the clipboard and paste it with Ctrl+V (supports Spanish accents and long prompts)."""
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    if press_enter:
        pyautogui.press("enter")
    return (
        f"Pasted {len(text)} characters"
        + (" and pressed enter" if press_enter else "")
        + _maybe_screenshot(screenshot_after, delay_ms)
    )


@mcp.tool()
def scroll(
    amount: int,
    x: float | None = None,
    y: float | None = None,
    normalized: bool = False,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Scroll vertically (positive = up, negative = down), optionally at (x, y). Supports normalized coords."""
    if x is not None and y is not None:
        px, py = _to_screen_xy(x, y, normalized)
        pyautogui.scroll(amount, x=px, y=py)
        msg = f"Scrolled {amount} at ({px}, {py})"
    else:
        pyautogui.scroll(amount)
        msg = f"Scrolled {amount}"
    return msg + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def mouse_drag(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    duration: float = 0.6,
    normalized: bool = False,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Move to (x1, y1) and drag with left button to (x2, y2). Supports normalized coords."""
    px1, py1 = _to_screen_xy(x1, y1, normalized)
    px2, py2 = _to_screen_xy(x2, y2, normalized)
    pyautogui.moveTo(px1, py1)
    pyautogui.dragTo(px2, py2, duration=duration, button="left")
    return f"Dragged from ({px1}, {py1}) to ({px2}, {py2})" + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def move_mouse(
    x: float,
    y: float,
    normalized: bool = False,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Move the mouse cursor to (x, y) without clicking. Supports normalized coords."""
    px, py = _to_screen_xy(x, y, normalized)
    pyautogui.moveTo(px, py)
    return f"Moved mouse to ({px}, {py})" + _maybe_screenshot(screenshot_after, delay_ms)


@mcp.tool()
def click_and_paste(
    x: float,
    y: float,
    text: str,
    press_enter: bool = False,
    normalized: bool = False,
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """Click at (x, y), paste text via clipboard (Ctrl+V), and optionally press Enter."""
    px, py = _to_screen_xy(x, y, normalized)
    pyautogui.click(x=px, y=py, button="left")
    time.sleep(0.1)
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    if press_enter:
        pyautogui.press("enter")
    return (
        f"Clicked ({px}, {py}) and pasted {len(text)} characters"
        + (" + enter" if press_enter else "")
        + _maybe_screenshot(screenshot_after, delay_ms)
    )


@mcp.tool()
def wait_and_screenshot(
    seconds: float = 1.0,
    max_width: int = 1280,
    format: str = "jpeg",
    quality: int = 80,
) -> str:
    """Wait for the given number of seconds and then take a screenshot."""
    if seconds > 0:
        time.sleep(seconds)
    return _save_screenshot(max_width=max_width, format=format, quality=quality)


@mcp.tool()
def open_files_in_dialog(
    folder_path: str,
    filenames: list[str],
    screenshot_after: bool = False,
    delay_ms: int = 300,
) -> str:
    """In an active Windows Open File dialog, navigate to folder_path and select the quoted filenames."""
    if not filenames:
        return "No filenames provided"

    pyperclip.copy(folder_path)
    pyautogui.hotkey("ctrl", "v")
    pyautogui.press("enter")
    time.sleep(0.4)

    quoted = " ".join(f'"{name.strip().strip(chr(34))}"' for name in filenames if name.strip())
    pyperclip.copy(quoted)
    pyautogui.hotkey("ctrl", "v")
    pyautogui.press("enter")

    return (
        f"Opened {len(filenames)} file(s) from {folder_path}"
        + _maybe_screenshot(screenshot_after, delay_ms)
    )


if __name__ == "__main__":
    mcp.run()
