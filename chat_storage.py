
import json
from pathlib import Path

CHAT_FILE = Path("chat_data.json")


def load_chat_data():

    if CHAT_FILE.exists():

        with open(CHAT_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    return {
        "chat_history": [],
        "chat_sessions": {},
        "chat_titles": {},
        "chat_counter": 1
    }


def save_chat_data(data):

    with open(CHAT_FILE, "w", encoding="utf-8") as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )
