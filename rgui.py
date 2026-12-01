import sublime
import sublime_plugin

from .getter import CodeGetter
from .sender import CodeSender

class RguiCommand(sublime_plugin.TextCommand):

    def run(self, edit, code=None, send_method=None, run_all=None, require_selection=False):

        window = self.view.window()
        
        if not window:
            sublime.status_message("RGUI: window not identified")
            return    

        if require_selection and all(s.empty() for s in self.view.sel()):
            sublime.status_message("RGUI: nothing selected")
            return

        if run_all:
            original_sel = [(s.a, s.b) for s in self.view.sel()] #remember selection
            self.view.run_command("select_all")

        getter = CodeGetter(self.view)
        sender = CodeSender(self.view, send_method=send_method, hwnd = window.hwnd())

        if code:
            code = getter.resolve(code)
        else:
            code = getter.get_code()

        if run_all:
            self.view.sel().clear()
            for a, b in original_sel:
                self.view.sel().add(sublime.Region(a, b))

        if not code.strip():
            return    
        
        sublime.set_timeout_async(lambda: sender.send_text(code))

