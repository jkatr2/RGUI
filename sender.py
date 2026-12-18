import sublime
import time
import ctypes
import os
import tempfile
from ctypes import wintypes

from .settings import Settings

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.restype = wintypes.BOOL
user32.CloseClipboard.restype = wintypes.BOOL
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SetWindowPos.restype = wintypes.BOOL
user32.IsIconic.argtypes = [wintypes.HWND]
user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]

kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]


FindWindow = ctypes.windll.user32.FindWindowW
GetMenu = ctypes.windll.user32.GetMenu
GetSubMenu = ctypes.windll.user32.GetSubMenu
GetMenuItemID = ctypes.windll.user32.GetMenuItemID
SendMessageTimeout = user32.SendMessageTimeoutW
SendMessageTimeout.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                               wintypes.LPARAM, wintypes.UINT, wintypes.UINT,
                               ctypes.POINTER(ctypes.c_size_t)]
SendMessageTimeout.restype = wintypes.LPARAM

EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]


HWND_TOPMOST    = -1
HWND_NOTOPMOST  = -2
SWP_NOMOVE      = 0x0002
SWP_NOSIZE      = 0x0001
WM_SYSCOMMAND   = 0x0112
SC_RESTORE       = 0xF120

SWP_NOACTIVATE = 0x0010
SW_SHOWNOACTIVATE = 4

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
WM_COMMAND = 0x0111


def rgui_runs_in_mdi_mode():
    """True if an RGui frame window (MDI mode) is open."""
    found = []

    def check_window(hwnd, lparam):
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, buf, 256)
        title = buf.value
        # "RGui", or "RGui - [R Console]" while the console is maximized
        if title in ("RGui", "RGui (32-bit)") or title.startswith(("RGui - [", "RGui (32-bit) - [")):
            found.append(hwnd)
            return False  # stop searching
        return True

    user32.EnumWindows(EnumWindowsProc(check_window), 0)
    return bool(found)


def set_clipboard_text(text, hwnd):
    data = text.encode("utf-16-le") + b"\x00\x00"
    for _ in range(20):  # another program may hold the clipboard open briefly
        if user32.OpenClipboard(hwnd):
            break
        time.sleep(0.01)
    else:
        return False
    try:
        user32.EmptyClipboard()
        h = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not h:
            return False
        p = kernel32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        kernel32.GlobalUnlock(h)
        if not user32.SetClipboardData(CF_UNICODETEXT, h):
            kernel32.GlobalFree(h)
            return False
        return True
    finally:
        user32.CloseClipboard()



class CodeSender:

    def __init__(self, view, send_method=None, hwnd=None):
        self.view = view
        self.settings = Settings(view)
        if send_method:
            self.send_method = send_method
        else:
            self.send_method = self.settings.get("send_method")
        self.hwnd = hwnd

    def send_text(self, cmd):
        cmd = cmd.rstrip()
        cmd = cmd.expandtabs(self.view.settings().get("tab_size", 4))
        send_method = self.send_method.lower()
        
        rid = self.find_rgui()
        if not rid:
            return

        if send_method == "r" or send_method == "r.post":
            self.send_to_r(cmd, rid)
        elif send_method == "r.tmp.file":
            self.send_to_r_tmp_file(cmd, rid)
        else:
            sublime.message_dialog("send method %s is not supported for current syntax." % send_method)

    def send_to_r(self, cmd, rid):

        self.bring_rgui_to_top(rid)

        self.paste_to_rgui(rid, cmd)
        

    def send_to_r_tmp_file(self, cmd, rid):
        tmp_fn = os.path.join(tempfile.gettempdir(), "tmp.R")
        
        self.bring_rgui_to_top(rid)

        tmp_file = open(tmp_fn, 'w', encoding='utf-8')
        tmp_file.write(cmd)
        tmp_file.close()

        self.paste_to_rgui(rid, "source('" + tmp_fn.replace(os.sep, "/") + "')")

    def find_rgui(self):
        
        rgui_title = self.settings.get('r_console_title', 'R Console')

        rid = FindWindow(None, rgui_title)

        if not rid:
            if rgui_runs_in_mdi_mode():
                sublime.message_dialog(
                    "RGui is running in MDI mode, which RGUI does not support.\n\n"
                    "In RGui, go to Edit > GUI preferences, select SDI, "
                    "click Save and restart RGui.")
            else:
                sublime.message_dialog("Rgui window '{}' not found.".format(rgui_title))        

        return rid

    def get_paste_id(self, rid):
        # RGui's Edit menu is the 2nd menu; Paste is its 2nd item
        # (0 = Copy, 1 = Paste). Positions are the same in every language.
        menu = GetMenu(rid)
        edit_menu = GetSubMenu(menu, 1)
        return GetMenuItemID(edit_menu, 1)

    def bring_rgui_to_top(self, rid):
        # restore RGui if minimized, without taking the focus from Sublime
        if user32.IsIconic(rid):
            user32.ShowWindowAsync(rid, SW_SHOWNOACTIVATE)

        # put RGui directly behind Sublime, above all other windows
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        if not user32.SetWindowPos(rid, self.hwnd, 0, 0, 0, 0, flags):
            print("RGUI: could not raise RGui, error", ctypes.get_last_error())

    def paste_to_rgui(self, rid, cmd):

        pasteid = self.get_paste_id(rid)

        if pasteid == -1:
            sublime.status_message("RGUI: RGui's Paste menu item not found")
            return

        old_clipboard = sublime.get_clipboard()

        if not set_clipboard_text(cmd + "\n", self.hwnd):
            sublime.status_message("RGUI: could not open the clipboard")
            return
        our_clipboard = user32.GetClipboardSequenceNumber()

        # trigger Edit > Paste and wait until RGui has handled it
        result = ctypes.c_size_t()
        ok = SendMessageTimeout(rid, WM_COMMAND, pasteid, 0,
                                0, 2000, ctypes.byref(result))
        if not ok:
            sublime.status_message("RGUI: RGui did not respond, code was not sent")

        # restore only if nobody else wrote to the clipboard meanwhile
        # (e.g. R itself after Ctrl+Insert)
        if user32.GetClipboardSequenceNumber() == our_clipboard:
            set_clipboard_text(old_clipboard, self.hwnd)

