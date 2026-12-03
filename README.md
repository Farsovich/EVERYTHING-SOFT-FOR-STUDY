# ⚠️ IMPORTANT NOTICE

> [!WARNING]
> **THIS SOFTWARE MAY CONTROL YOUR KEYBOARD AND MOUSE!**
>
> Don't worry, though — it's only for good purposes! 😍❤️

This project was written with the help of AI and **reviewed by a human 10 times**, so everything has been carefully checked.

---

## 📦 Dependencies & Installation

**Requirements:** Python 3.9 or newer (Windows).

### 1. Check your Python version
```bash
python --version
```

### 2. Install required dependencies
```bash
pip install pynput
```

---

## Usage

1. Put your text into `text.txt` (UTF-8 is recommended; `cp1251` also works).
2. Run the script:

   ```bash
   python typewriter.py
   ```

3. You get **7 seconds** of countdown — switch to the window you want to type into (Notepad, Word, a browser field, a chat, …).
4. The script starts pressing keys, 0.2 s per character.
5. Press **Esc** at any time to stop.

To type a different file:

```bash
python typewriter.py -f notes.txt
```

### Options

| Option | Default | Description |
| --- | --- | --- |
| `-f, --file` | `text.txt` next to the script | File to type |
| `-d, --delay` | `0.2` | Pause between key presses, seconds |
| `-s, --start` | `7` | Countdown before typing starts, seconds |
| `-e, --enter` | off | Press Enter after the whole file is typed |
| `-q, --quiet` | off | Hide the progress line in the console |
| `--encoding` | auto | Force file encoding (`utf-8`, `cp1251`, …) |

### Examples

```bash
# Type the default text.txt
python typewriter.py

# Type a specific file, faster, with a 3 second countdown
python typewriter.py -f poem.txt -d 0.05 -s 3

# Type the file and press Enter at the end (e.g. to send a message)
python typewriter.py -e

# Silence the progress output
python typewriter.py -q
```

## How it works

1. The file is read and line endings are normalised (`CRLF`/`CR` → `LF`) so newlines never double up.
2. A countdown is shown in the console while you focus the target window.
3. Each character is sent through `pynput.keyboard.Controller`:
   - `\n` → **Enter**
   - `\t` → **Tab**
   - anything else → the corresponding Unicode key press
4. A global listener watches for **Esc** and aborts typing immediately.

Because the input is injected at the system level, it works with almost any application that accepts keyboard input.

## Formatting and encodings

- Spaces are never trimmed — indentation and double spaces are preserved.
- Blank lines become an extra Enter press.
- The file encoding is auto-detected: `UTF-8 with BOM` → `UTF-8` → `cp1251`. Use `--encoding` if your file is in another encoding.

<sub>Made with LOVE and Farsovich.</sub>
