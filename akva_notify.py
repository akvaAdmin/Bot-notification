#!/usr/bin/env python3
"""Сповіщення в Telegram про бекап akva.

Запуск:
  akva_notify.py setup     - перевірити токен, визначити чат, надіслати пробне
  akva_notify.py daily     - щоденне повідомлення (лише о годині DAILY_HOUR)
  akva_notify.py "текст"   - надіслати свій текст
"""
import json
import shlex
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# Файл налаштувань лежить у тій самій папці, що й цей скрипт
CONF = Path(__file__).resolve().parent / "akva-notify.conf"


def load_config():
    """Читає рядки виду НАЗВА="значення"  # коментар  і повертає словник."""
    config = {}
    for line in CONF.read_text(encoding="utf-8").splitlines():
        parts = shlex.split(line, comments=True)   # прибирає лапки й коментарі
        if parts and "=" in parts[0]:
            name, value = parts[0].split("=", 1)
            config[name] = value.strip()
    return config


def call_api(token, method, **params):
    """Викликає метод Telegram Bot API. Повертає поле result або None, якщо не вдалося."""
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params).encode()
    for attempt in range(3):                       # три спроби, якщо мережа підвела
        try:
            with urllib.request.urlopen(url, data=data, timeout=30) as response:
                return json.load(response)["result"]
        except urllib.error.HTTPError as error:    # Telegram відповів відмовою
            print(f"Telegram відмовив: {error.code} {error.reason}")
            return None
        except (OSError, ValueError) as error:     # немає зв'язку або дивна відповідь
            # друкуємо лише тип помилки: у її тексті може опинитися токен
            print(f"Спроба {attempt + 1}: {type(error).__name__}")
            time.sleep(2)
    return None


def send(config, text):
    """Надсилає повідомлення в чат. Повертає True, якщо вдалося."""
    token = config.get("BOT_TOKEN")
    chat_id = config.get("CHAT_ID")
    if token and chat_id and call_api(token, "sendMessage", chat_id=chat_id, text=text):
        return True
    print(f"{datetime.now():%F %T} повідомлення в Telegram не надіслано (перевірте {CONF})")
    return False


def find_chat_id(token):
    """Шукає чат, з якого боту писали останнім."""
    for update in reversed(call_api(token, "getUpdates") or []):
        for event in update.values():
            if isinstance(event, dict) and "chat" in event:
                return str(event["chat"]["id"])
    return None


def setup(config):
    token = config.get("BOT_TOKEN")
    if not token:
        print(f"Впишіть BOT_TOKEN у {CONF}")
        return False
    if not call_api(token, "getMe"):
        print("Токен не прийнято.")
        return False
    if not config.get("CHAT_ID"):
        chat_id = find_chat_id(token)
        if not chat_id:
            print("Чат не знайдено. Напишіть боту /start і повторіть.")
            return False
        text = CONF.read_text(encoding="utf-8")
        CONF.write_text(text.replace('CHAT_ID=""', f'CHAT_ID="{chat_id}"', 1), encoding="utf-8")
        config["CHAT_ID"] = chat_id
        print(f"CHAT_ID записано: {chat_id}")
    if not send(config, "✅ Сповіщення бекапу akva підключено"):
        return False
    print("Готово, перевірте Telegram.")
    return True


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    command = sys.argv[1]
    config = load_config()

    if command == "setup":
        ok = setup(config)
    elif command == "daily":
        if datetime.now().hour != int(config["DAILY_HOUR"]):
            return 0                               # ще не час
        ok = send(config, config["DAILY_TEXT"])
    else:
        ok = send(config, command)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
