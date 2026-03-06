import sublime

class Settings:

    def __init__(self, view):
        self.settings = sublime.load_settings("RGUI.sublime-settings")
        self.view = view

    def get(self, key, default=None):

        window = sublime.active_window()

        if window:
            project_data = window.project_data() or {}
            project_settings = project_data.get("settings", {}).get("RGUI", {})
            if key in project_settings:
                return project_settings[key]

        return self.settings.get(key, default)

    def set(self, key, value):

        window = sublime.active_window()

        if window:
            project_data = window.project_data() or {}
            project_settings = project_data.get("settings", {}).get("RGUI", {})

            if key in project_settings:
                project_settings[key] = value
                window.set_project_data(project_data)
                return

        self.settings.set(key, value)

        sublime.save_settings('RGUI.sublime-settings')
