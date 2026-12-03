#!/usr/bin/env python3
"""Types the contents of a text file into the active window, key by key.

Folder layout:

    my_folder/
        typewriter.py     <- this script
        text.txt          <- your text goes here

Run:
    python typewriter.py                 # types text.txt next to the script
    python typewriter.py -f notes.txt    # types another file

How it works:
    1. A countdown is shown (7 seconds by default).
    2. While it runs, switch to the window you want to type into.
    3. After the countdown the file is replayed exactly as written:
       every character is a real key press with a 0.2 s pause,
       "\\n" presses Enter, "\\t" presses Tab, spaces are kept as-is.
    4. Esc stops typing immediately.

Requires: pip install pynput
"""

import argparse
import sys
import threading
import time
from pathlib import Path

DEFAULT_FILENAME = "text.txt"
# Tried in order when the file encoding is not given explicitly.
ENCODING_CHAIN = ("utf-8-sig", "utf-8", "cp1251")
TEMPLATE = (
    "Пример текста для проверки.\n"
    "\n"
    "  Строка с отступом в начале.\n"
    "Строка с   несколькими   пробелами.\n"
)


def setup_stdout() -> None:
    """Use UTF-8 in the console so non-ASCII text does not fail on Windows."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def script_dir() -> Path:
    return Path(__file__).resolve().parent


def resolve_path(raw: str | None) -> Path:
    """Returns the file to type; relative paths are taken from the CWD."""
    if not raw:
        return script_dir() / DEFAULT_FILENAME
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (Path.cwd() / path).resolve()


def read_text(path: Path, encoding: str | None) -> str:
    """Reads the file and normalises CRLF/CR to LF so Enters are not doubled."""
    encodings = (encoding,) if encoding else ENCODING_CHAIN
    for enc in encodings:
        try:
            data = path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
        except OSError as exc:
            sys.exit(f"Error: cannot read {path}: {exc}")
        return data.replace("\r\n", "\n").replace("\r", "\n")
    sys.exit(
        f"Error: cannot decode {path} with {', '.join(encodings)}. "
        "Save it as UTF-8 or pass --encoding."
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Types a text file character by character into the active window."
    )
    parser.add_argument(
        "-f",
        "--file",
        help=f"Text file to type (default: {DEFAULT_FILENAME} next to the script).",
    )
    parser.add_argument(
        "-d",
        "--delay",
        type=float,
        default=0.2,
        help="Pause between key presses in seconds (default: 0.2).",
    )
    parser.add_argument(
        "-s",
        "--start",
        type=int,
        default=7,
        help="Countdown before typing starts in seconds (default: 7).",
    )
    parser.add_argument(
        "-e",
        "--enter",
        action="store_true",
        help="Press Enter after the whole file is typed.",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Do not show typing progress in the console.",
    )
    parser.add_argument(
        "--encoding",
        help="Force file encoding (e.g. utf-8, cp1251). Auto-detected by default.",
    )
    return parser.parse_args()


def countdown(seconds: int, abort: threading.Event) -> None:
    """Single-line countdown that can be cancelled with Esc."""
    for remaining in range(seconds, 0, -1):
        sys.stdout.write(f"\rTyping starts in {remaining}s...   ")
        sys.stdout.flush()
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            if abort.is_set():
                raise KeyboardInterrupt
            time.sleep(0.05)
    sys.stdout.write("\r" + " " * 40 + "\r")
    sys.stdout.flush()


def press_char(kb, key_enum, char: str) -> None:
    """Sends a single character as a key press."""
    if char in ("\n", "\r"):
        kb.press(key_enum.enter)
        kb.release(key_enum.enter)
    elif char == "\t":
        kb.press(key_enum.tab)
        kb.release(key_enum.tab)
    else:
        kb.type(char)


def show_progress(done: int, total: int) -> None:
    percent = done * 100 // total
    sys.stdout.write(f"\rTyping: {done}/{total} chars ({percent}%)   ")
    sys.stdout.flush()


def type_text(
    kb,
    key_enum,
    text: str,
    delay: float,
    abort: threading.Event,
    quiet: bool,
) -> None:
    """Presses the keys one by one, preserving every character of the file."""
    total = len(text)
    for index, char in enumerate(text, 1):
        if abort.is_set():
            raise KeyboardInterrupt
        press_char(kb, key_enum, char)
        if not quiet and (index % 5 == 0 or index == total):
            show_progress(index, total)
        time.sleep(delay)


def main() -> None:
    setup_stdout()
    args = parse_args()

    if args.delay < 0:
        sys.exit("Error: --delay cannot be negative.")
    if args.start < 0:
        sys.exit("Error: --start cannot be negative.")

    path = resolve_path(args.file)
    if not path.exists():
        if path.name == DEFAULT_FILENAME and path.parent == script_dir():
            path.write_text(TEMPLATE, encoding="utf-8")
            print(f"Created {path}.")
            print("Put your text into it and run the script again.")
            return
        sys.exit(f"Error: file not found: {path}")

    text = read_text(path, args.encoding)
    if not text:
        sys.exit(f"Error: {path} is empty.")

    try:
        from pynput.keyboard import Controller, Key, Listener
    except ImportError:
        sys.exit("pynput is required. Install it with: pip install pynput")

    abort = threading.Event()

    def on_press(key) -> None:
        if key == Key.esc:
            abort.set()

    listener = Listener(on_press=on_press)
    listener.start()

    kb = Controller()
    try:
        print(f"Typing {path.name}: {len(text)} chars.")
        print("Switch to the window you want to type into. Esc stops it.")
        countdown(args.start, abort)

        type_text(kb, Key, text, args.delay, abort, args.quiet)

        if args.enter:
            kb.press(Key.enter)
            kb.release(Key.enter)

        if not args.quiet:
            sys.stdout.write("\r" + " " * 40 + "\r")
            sys.stdout.flush()
        print("Done.")
    except KeyboardInterrupt:
        if not args.quiet:
            sys.stdout.write("\r" + " " * 40 + "\r")
            sys.stdout.flush()
        print("Stopped.")
    finally:
        listener.stop()


if __name__ == "__main__":
    main()
