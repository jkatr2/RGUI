import sublime
import re
import time
import ctypes
import os
import tempfile

from .settings import Settings

PostMessage = ctypes.windll.user32.PostMessageA
FindWindow = ctypes.windll.user32.FindWindowW
SetWindowPos = ctypes.windll.user32.SetWindowPos

GetMenu = ctypes.windll.user32.GetMenu
GetSubMenu = ctypes.windll.user32.GetSubMenu
GetMenuItemInfo = ctypes.windll.user32.GetMenuItemInfoW
GetMenuItemCount = ctypes.windll.user32.GetMenuItemCount
GetMenuStringW = ctypes.windll.user32.GetMenuStringW
GetMenuItemCount = ctypes.windll.user32.GetMenuItemCount
GetMenuStringW = ctypes.windll.user32.GetMenuStringW
GetMenuItemID = ctypes.windll.user32.GetMenuItemID

HWND_TOPMOST    = -1
HWND_NOTOPMOST  = -2
SWP_NOMOVE      = 0x0002
SWP_NOSIZE      = 0x0001
WM_SYSCOMMAND   = 0x0112
SC_RESTORE       = 0xF120


class CodeSender:

    def __init__(self, view, send_method=None, hwnd=None):
        self.view = view
        self.settings = Settings(view)
        if send_method:
            self.send_method = send_method
        else:
            self.send_method = self.settings.get("send_method")
        self.hwnd = hwnd
        self.r_paste_delay = self.settings.get("r_paste_delay", 0.01)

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
        
        rgui_title = self.settings.get('r_console_title', 'R Console (64-bit)')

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

        cb = sublime.get_clipboard()

        sublime.set_clipboard(cmd + "\n")


        #paste command to R
        PostMessage(rid, 7, pasteid, 0)  # set focus
        time.sleep(self.r_paste_delay)
        PostMessage(rid, 273, pasteid, 0)  # click
        time.sleep(self.r_paste_delay)        

        #reset clipboard
        sublime.set_clipboard(cb)