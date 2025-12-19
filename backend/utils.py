# backend/utils.py

import os
from pathlib import Path


def ensure_data_dir(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())
