import os
from datetime import datetime
from .utils import ensure_data_dir

NOTES_DIR = "data/notes"

def save_note_to_file(title: str, content: str) -> str:
    """
    Tallentaa muistiinpanon tekstitiedostoon ja palauttaa polun.
    """
    # huolehditaan että hakemisto on olemassa
    dummy_path = os.path.join(NOTES_DIR, "dummy.txt")
    ensure_data_dir(dummy_path)

    # siistitään otsikosta tiedostonimeen sopiva
    safe_title = "".join(
        c for c in title if c.isalnum() or c in (" ", "_", "-")
    ).strip()
    if not safe_title:
        safe_title = "muistiinpano"

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{safe_title}.txt"
    path = os.path.join(NOTES_DIR, filename)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    return path
