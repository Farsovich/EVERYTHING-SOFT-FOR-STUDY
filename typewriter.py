#!/usr/bin/env python3
"""Имитирует настоящие нажатия клавиш в активном окне.

Запуск:
    python typewriter.py "Привет, мир!"
    python typewriter.py            # спросит текст в консоли

Как работает:
    1. Показывается обратный отсчёт (по умолчанию 7 секунд).
    2. Пока он идёт — переключитесь в окно, куда нужно печатать.
    3. После отсчёта каждый символ отправляется в систему
       как реальное нажатие клавиши с паузой 0.2 секунды.
    4. Esc — аварийная остановка.

Требуется пакет: pip install pynput
"""

import argparse
import sys
import threading
import time


def setup_stdout() -> None:
    """UTF-8 в консоли, чтобы кириллица не падала на Windows."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Имитирует посимвольный ввод текста в активном окне."
    )
    parser.add_argument(
        "text",
        nargs="*",
        help="Текст для ввода. Если не указан, скрипт спросит его в консоли.",
    )
    parser.add_argument(
        "-d",
        "--delay",
        type=float,
        default=0.2,
        help="Пауза между нажатиями в секундах (по умолчанию 0.2).",
    )
    parser.add_argument(
        "-s",
        "--start",
        type=int,
        default=7,
        help="Обратный отсчёт перед вводом в секундах (по умолчанию 7).",
    )
    parser.add_argument(
        "-e",
        "--enter",
        action="store_true",
        help="Нажать Enter после ввода текста.",
    )
    return parser.parse_args()


def countdown(seconds: int, abort: threading.Event) -> None:
    """Обратный отсчёт в одной строке, прерывается по Esc."""
    for remaining in range(seconds, 0, -1):
        sys.stdout.write(f"\rПечать начнётся через {remaining} с...   ")
        sys.stdout.flush()
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            if abort.is_set():
                raise KeyboardInterrupt
            time.sleep(0.05)
    sys.stdout.write("\r" + " " * 40 + "\r")
    sys.stdout.flush()


def press_char(kb, key_enum, char: str) -> None:
    """Отправляет один символ как нажатие клавиши."""
    if char in ("\n", "\r"):
        kb.press(key_enum.enter)
        kb.release(key_enum.enter)
    elif char == "\t":
        kb.press(key_enum.tab)
        kb.release(key_enum.tab)
    else:
        kb.type(char)


def type_text(kb, key_enum, text: str, delay: float, abort: threading.Event) -> None:
    """Поочерёдно «нажимает» клавиши с заданной паузой."""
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
            text = input("Введите текст для печати: ")
        except (EOFError, KeyboardInterrupt):
            sys.exit("\nОтменено.")

    if args.delay < 0:
        sys.exit("Ошибка: --delay не может быть отрицательным.")
    if args.start < 0:
        sys.exit("Ошибка: --start не может быть отрицательным.")

    try:
        from pynput.keyboard import Controller, Key, Listener
    except ImportError:
        sys.exit("Нужен пакет pynput. Установите: pip install pynput")

    abort = threading.Event()

    def on_press(key) -> None:
        if key == Key.esc:
            abort.set()

    listener = Listener(on_press=on_press)
    listener.start()

    try:
        print("Переключитесь в окно, куда нужно печатать. Esc — остановить.")
        countdown(args.start, abort)

        kb = Controller()
        type_text(kb, Key, text, args.delay, abort)

        if args.enter:
            kb.press(Key.enter)
            kb.release(Key.enter)

        print("Готово.")
    except KeyboardInterrupt:
        print("\nОстановлено.")
    finally:
        listener.stop()


if __name__ == "__main__":
    main()
