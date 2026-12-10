# rgui for Sublime Text
![RGUI demo](demo.gif)

Send code from Sublime Text to rgui on Windows.

### Relation to SendCode

This package is based on randy3k's [SendCode](https://github.com/randy3k/SendCode). SendCode sends code to many programs on macOS, Windows and Linux. RGUI only works with RGui on Windows and offers the following:

- **Run code through a temp file** (<kbd>F5</kbd>, <kbd>F6</kbd>): the code is saved to a temporary file and run with `source()`, so execution stops at the first error.
- **Keeps your clipboard**: the clipboard is used to transfer code, and your previous clipboard text is restored afterwards.
- **Export to Excel** (<kbd>Ctrl+Insert</kbd>): copies the selected R object as a tab-separated table to the clipboard, ready to paste into Excel.
- **R shortcuts**: set the working directory to the current file (<kbd>F4</kbd>) and clear the workspace (<kbd>F12</kbd>).
- **Setup for RGui only**: no choice of target program is needed.

If you work with RStudio, a terminal, or R on macOS or Linux, use SendCode instead.

### Features

- Work with multiple rgui's. Code will be sent to the last active rgui.
- Send code as text directly to the rgui console or source a temp file containing selected code (sourcing a temp file is helpful in that the execution breaks off at the first error in the selected code).
- Send code from unsaved file (helpful for quick debugs).
- Work with clipboard within rgui (helpful for quick data transfers, e.g. to Excel)

### Requirements

- Windows
- R for Windows, which includes RGui: https://cran.r-project.org/bin/windows/base/
- Sublime Text: https://www.sublimetext.com/download

### Installation

#### With Package Control (recommended, updates automatically)

1. In Sublime Text, press <kbd>Ctrl+Shift+P</kbd>, type `Install Package Control` and press Enter. Skip this step if Package Control is already installed.
2. Press <kbd>Ctrl+Shift+P</kbd>, choose **Package Control: Add Repository** and enter:
   ```
   https://raw.githubusercontent.com/jkatr2/RGUI/main/repository.json
   ```
3. Press <kbd>Ctrl+Shift+P</kbd>, choose **Package Control: Install Package** and select **RGUI**.

#### Manual installation

1. On this GitHub page, click **Code > Download ZIP** and extract the ZIP file.
2. Rename the extracted folder to exactly `RGUI`. GitHub adds a suffix such as `-main`, and the package does not work under that name.
3. In Sublime Text, go to **Preferences > Browse Packages...**. This opens the Packages folder.
4. Move the `RGUI` folder into it, then restart Sublime Text. The structure should look like this:

```
Packages/
└── RGUI/
    ├── rgui.py
    ├── ...
```

5. Check that **Preferences > Package Settings > RGUI** now exists in Sublime Text.


### Set up RGui
Rgui has to be in the SDI mode for the package to be able to find it.

1. Start RGui and go to **Edit > GUI preferences**.
2. Select **SDI**, click **Save**, keep the suggested file location, then restart RGui.
3. Compare the title bar of the RGui console window with the `r_console_title` setting (default: `R Console`). If it differs, open **Preferences > Package Settings > RGUI > Settings** in Sublime Text and add the exact title in the right-hand file, for example:

```json
{
    "r_console_title": "R Console (64-bit)"
}
```


### Usage

Default keybindings:

The shortcuts work in R files and Plain Text tabs (including new, unsaved tabs).

- <kbd>F4</kbd>

    Sets the working directory to the path of the current file.

- <kbd>F5</kbd>

    Sources the whole (unsaved) script as a temp file. Equivalent to select all and <kbd>f6</kbd> (see below).

- <kbd>F6</kbd>

    Sources the selected text as a temp file. Does nothing if no text is selected.

- <kbd>F7</kbd>

    If text is selected, sends the text to the rgui (as copy and paste would). If no text is selected, then it sends the current line (or block). Finally, it moves the cursor to the next line.

- <kbd>F12</kbd>

    Removes all objects from the R-workspace.

- <kbd>Ctrl+Insert</kbd>

    Copies the contents of selected variable or the selected code output to the clipboard.

### Troubleshooting

1. RGui window not found
    Make sure RGui is running and set to SDI mode (Edit > GUI preferences > SDI, then restart RGui). In the default MDI mode the plugin cannot find the console window. Also check that the r_console_title setting matches your RGui console window title exactly.
2. Clipboard is overwritten
    The plugin temporarily uses the system clipboard to transfer code. Your previous text clipboard content is restored afterwards, unless something else (for example R after Ctrl+Insert) wrote to the clipboard in the meantime. Non-text content such as images or Excel cells is not restored.
3. Multi-line code doesn't execute fully
    For very long or complex code selections, use the 'F6' method (see the default keybindings). This writes the code to a temp file and calls source() in RGui, which is more reliable for multi-line code.
4. Windows only
    This plugin uses the Windows API (ctypes.windll) to communicate with RGui and does not work on macOS or Linux.
