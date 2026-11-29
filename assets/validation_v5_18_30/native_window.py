"""Restore only the owned test window when Windows minimizes the fullscreen renderer."""

import ctypes
from ctypes import wintypes


def keep_display_on():
    return bool(ctypes.windll.kernel32.SetThreadExecutionState(0x80000003))


def release_display():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)


def restore_game(pid):
    user = ctypes.windll.user32
    kernel = ctypes.windll.kernel32
    handles = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def collect(hwnd, unused):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            name = ctypes.create_unicode_buffer(128)
            user.GetClassNameW(hwnd, name, len(name))
            if user.IsWindowVisible(hwnd) and name.value not in (
                "ConsoleWindowClass",
                "tooltips_class32",
            ):
                handles.append((hwnd, name.value))
        return True

    user.EnumWindows(collect, 0)
    if not handles:
        return {}
    hwnd, class_name = handles[0]
    active = user.GetForegroundWindow()
    original_minimized = bool(user.IsIconic(hwnd))
    current_thread = kernel.GetCurrentThreadId()
    active_thread = user.GetWindowThreadProcessId(active, None) if active else 0
    attached = (
        active_thread
        and active_thread != current_thread
        and user.AttachThreadInput(current_thread, active_thread, True)
    )
    try:
        user.ShowWindow(hwnd, 9 if original_minimized else 5)
        user.BringWindowToTop(hwnd)
        user.SetForegroundWindow(hwnd)
    finally:
        if attached:
            user.AttachThreadInput(current_thread, active_thread, False)
    return {
        "window_class": class_name,
        "initially_minimized": original_minimized,
        "foreground": user.GetForegroundWindow() == hwnd,
        "minimized": bool(user.IsIconic(hwnd)),
    }
