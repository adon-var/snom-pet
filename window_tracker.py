import sys
import subprocess
import shutil
import re

def get_visible_windows(screen_w: int, screen_h: int):
    """Cross-platform visible window detector (Windows Win32 API + Linux X11)."""
    windows = []
    if sys.platform.startswith("win"):
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            EnumWindows = user32.EnumWindows
            EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            IsWindowVisible = user32.IsWindowVisible
            GetWindowTextLengthW = user32.GetWindowTextLengthW
            GetWindowTextW = user32.GetWindowTextW
            GetWindowRect = user32.GetWindowRect

            def foreach_window(hwnd, lParam):
                if IsWindowVisible(hwnd):
                    length = GetWindowTextLengthW(hwnd)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        GetWindowTextW(hwnd, buff, length + 1)
                        title = buff.value.lower()
                        if "snom" in title or "berry" in title or "program manager" in title:
                            return True
                        rect = wintypes.RECT()
                        if GetWindowRect(hwnd, ctypes.byref(rect)):
                            x, y = rect.left, rect.top
                            w, h = rect.right - rect.left, rect.bottom - rect.top
                            if w >= 120 and h >= 80 and -20 <= x < screen_w and 0 <= y < screen_h - 60:
                                windows.append({"id": str(hwnd), "x": max(0, x), "y": max(10, y), "w": w, "h": h})
                return True

            EnumWindows(EnumWindowsProc(foreach_window), 0)
            return windows
        except Exception:
            return []

    if shutil.which("wmctrl"):
        try:
            out = subprocess.check_output(["wmctrl", "-lG"], text=True, stderr=subprocess.DEVNULL)
            for line in out.splitlines():
                parts = line.split(None, 7)
                if len(parts) < 7 or parts[1] == "-1":
                    continue
                wid = parts[0]
                x, y, w, h = int(parts[2]), int(parts[3]), int(parts[4]), int(parts[5])
                title = parts[7] if len(parts) > 7 else ""
                if "snom" in title.lower() or "berry" in title.lower():
                    continue
                if w >= 120 and h >= 80 and 0 <= x < screen_w and 20 <= y < screen_h - 60:
                    windows.append({"id": wid, "x": x, "y": y, "w": w, "h": h})
            return windows
        except Exception:
            pass

    if shutil.which("xprop") and shutil.which("xwininfo"):
        try:
            root_out = subprocess.check_output(["xprop", "-root", "_NET_CLIENT_LIST_STACKING"], text=True, stderr=subprocess.DEVNULL)
            for wid in reversed(re.findall(r"0x[0-9a-fA-F]+", root_out)):
                info = subprocess.check_output(["xwininfo", "-id", wid], text=True, stderr=subprocess.DEVNULL)
                if "Map State: IsViewable" not in info:
                    continue
                mx = re.search(r"Absolute upper-left X:\s+(-?\d+)", info)
                my = re.search(r"Absolute upper-left Y:\s+(-?\d+)", info)
                mw = re.search(r"Width:\s+(\d+)", info)
                mh = re.search(r"Height:\s+(\d+)", info)
                if mx and my and mw and mh:
                    x, y, w, h = int(mx.group(1)), int(my.group(1)), int(mw.group(1)), int(mh.group(1))
                    if w >= 120 and h >= 80 and 0 <= x < screen_w and 20 <= y < screen_h - 60:
                        windows.append({"id": wid, "x": x, "y": y, "w": w, "h": h})
        except Exception:
            pass
    return windows
