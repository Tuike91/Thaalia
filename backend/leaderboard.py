import json
import os
from typing import List, Dict, Any
from datetime import datetime

from .config import LEADERBOARD_PATH
from .utils import ensure_data_dir


def load_leaderboard() -> List[Dict[str, Any]]:
    if not os.path.exists(LEADERBOARD_PATH):
        return []
    with open(LEADERBOARD_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_leaderboard(entries: List[Dict[str, Any]]):
    ensure_data_dir(LEADERBOARD_PATH)
    with open(LEADERBOARD_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def add_score(name: str, score: int):
    entries = load_leaderboard()
    entries.append(
        {
            "name": name,
            "score": score,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }
    )
    entries = sorted(entries, key=lambda e: e["score"], reverse=True)
    save_leaderboard(entries)


def get_top_scores(n: int = 10) -> List[Dict[str, Any]]:
    entries = load_leaderboard()
    return entries[:n]
