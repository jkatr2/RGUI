import sublime
import time
import ctypes
import os
import tempfile
from ctypes import wintypes

from .settings import Settings

PostMessage = ctypes.windll.user32.PostMessageA
FindWindow = ctypes.windll.user32.FindWindowW
SetWindowPos = ctypes.windll.user32.SetWindowPos

GetMenu = ctypes.windll.user32.GetMenu
GetSubMenu = ctypes.windll.user32.GetSubMenu
GetMenuItemCount = ctypes.windll.user32.GetMenuItemCount
GetMenuStringW = ctypes.windll.user32.GetMenuStringW
GetMenuItemID = ctypes.windll.user32.GetMenuItemID

HWND_TOPMOST    = -1
HWND_NOTOPMOST  = -2
SWP_NOMOVE      = 0x0002
SWP_NOSIZE      = 0x0001
WM_SYSCOMMAND   = 0x0112
SC_RESTORE       = 0xF120


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetClipboardSequenceNumber.restype = wintypes.DWORD

user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.restype = wintypes.BOOL
user32.CloseClipboard.restype = wintypes.BOOL
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]

SendMessageTimeout = user32.SendMessageTimeoutW
SendMessageTimeout.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                               wintypes.LPARAM, wintypes.UINT, wintypes.UINT,
                               ctypes.POINTER(ctypes.c_size_t)]
SendMessageTimeout.restype = wintypes.LPARAM

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
WM_COMMAND = 0x0111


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
            sublime.message_dialog("Rgui window '{}' not found.".format(rgui_title))
        return rid

    def get_paste_id(self, rid):

        menu = GetMenu(rid)          # main menu bar
        edit_menu = GetSubMenu(menu, 1)  # Edit is the second menu (index 1)
        
        # enumerate items to find Paste
        count = GetMenuItemCount(edit_menu)
        for i in range(count):
            buf = ctypes.create_unicode_buffer(256)
            GetMenuStringW(edit_menu, i, buf, 256, 0x00000400)  # MF_BYPOSITION
            if "paste" in buf.value.lower():
                return GetMenuItemID(edit_menu, i)
        
        # fallback to hardcoded value (289 R4.4.2, R 4.0.2, R 4.5.1)
        print('get_paste_id: paste menu id not found, fallback to default')
        return 289 

    def bring_rgui_to_top(self, rid):
        
        if ctypes.windll.user32.IsIconic(rid): #if minimized
            PostMessage(rid, WM_SYSCOMMAND, SC_RESTORE, 0) #restore

        SetWindowPos(rid,HWND_TOPMOST,None,None,None,None, SWP_NOMOVE | SWP_NOSIZE) #change z-order
        SetWindowPos(rid,HWND_NOTOPMOST,None,None,None,None, SWP_NOMOVE | SWP_NOSIZE) #change z-order
        
        #PostMessage(self.hwnd, WM_SYSCOMMAND, SC_RESTORE, 0) #restore

        SetWindowPos(self.hwnd,HWND_TOPMOST,None,None,None,None, SWP_NOMOVE | SWP_NOSIZE) #change z-order
        SetWindowPos(self.hwnd,HWND_NOTOPMOST,None,None,None,None, SWP_NOMOVE | SWP_NOSIZE) #change z-order        

    def paste_to_rgui(self, rid, cmd):

        pasteid = self.get_paste_id(rid)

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

