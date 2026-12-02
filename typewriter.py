#!/usr/bin/env python3
"""Simulates real key presses in the active window.

Usage:
    python typewriter.py "Hello, world!"
    python typewriter.py            # prompts for the text in the console

How it works:
    1. A countdown is shown (7 seconds by default).
    2. While it runs, switch to the window you want to type into.
    3. After the countdown, every character is sent to the system
       as a real key press with a 0.2 second pause.
    4. Esc stops typing immediately.

Requires: pip install pynput
"""

import argparse
import sys
import threading
import time


def setup_stdout() -> None:
    """Use UTF-8 in the console so non-ASCII text does not fail on Windows."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Types text character by character into the active window."
    )
    parser.add_argument(
        "text",
        nargs="*",
        help="Text to type. If omitted, the script prompts for it.",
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
        help="Press Enter after typing the text.",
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


def type_text(kb, key_enum, text: str, delay: float, abort: threading.Event) -> None:
    """Presses the keys one by one with the given pause between them."""
    for char in text:
        if abort.is_set():
            raise KeyboardInterrupt
        press_char(kb, key_enum, char)
        time.sleep(delay)


def main() -> None:
    setup_stdout()
    args = parse_args()

    text = " ".join(args.text)
    if not text:
        try:
            text = input("Enter the text to type: ")
        except (EOFError, KeyboardInterrupt):
            sys.exit("\nCancelled.")

    if args.delay < 0:
        sys.exit("Error: --delay cannot be negative.")
    if args.start < 0:
        sys.exit("Error: --start cannot be negative.")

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

    try:
        print("Switch to the window you want to type into. Esc stops it.")
        countdown(args.start, abort)

        kb = Controller()
        type_text(kb, Key, text, args.delay, abort)

        if args.enter:
            kb.press(Key.enter)
            kb.release(Key.enter)

        print("Done.")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        listener.stop()


if __name__ == "__main__":
    main()
