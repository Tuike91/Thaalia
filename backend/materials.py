import os
import pickle
import uuid
from typing import List, Dict, Any
from io import BytesIO

from PyPDF2 import PdfReader
from docx import Document

from .utils import ensure_data_dir, normalize_whitespace
from .config import MATERIALS_PATH, MAX_MATERIAL_CHARS


def _empty_store() -> Dict[str, Any]:
    """
    Yhtenäinen rakenne:
    {
      "files": [
         {
            "id": str,
            "name": str,
            "text": str,
            "original_length": int,
            "used_length": int,
            "truncated": bool,
            "enabled": bool,
         },
         ...
      ]
    }
    """
    return {"files": []}


def load_material_store() -> Dict[str, Any]:
    """
    Lataa materiaalivaraston.
    Tukee sekä uutta ("files") että vanhaa ("file") rakennetta.
    Vanha rakenne migroidaan automaattisesti uuteen.
    """
    if not os.path.exists(MATERIALS_PATH):
        return _empty_store()

    with open(MATERIALS_PATH, "rb") as f:
        store = pickle.load(f)

    # Jos käytössä vanha rakenne: {"file": {...} | None}
    if "files" not in store and "file" in store:
        files = []
        file_entry = store.get("file")
        if file_entry:
            files.append(
                {
                    "id": str(uuid.uuid4()),
                    "name": file_entry.get("name", "materiaali"),
                    "text": file_entry.get("text", ""),
                    "original_length": file_entry.get("original_length"),
                    "used_length": file_entry.get("used_length"),
                    "truncated": file_entry.get("truncated", False),
                    "enabled": True,
                }
            )
        store = {"files": files}
        # tallennetaan migroitu rakenne takaisin
        save_material_store(store)

    # varmistetaan, että "files" avain on olemassa
    if "files" not in store:
        store["files"] = []

    return store


def save_material_store(store: Dict[str, Any]):
    ensure_data_dir(MATERIALS_PATH)
    with open(MATERIALS_PATH, "wb") as f:
        pickle.dump(store, f)


def extract_text(file_data, filename: str) -> str:
    """
    Lukee tekstin PDF-, DOCX- tai TXT-tiedostosta.
    """
    name = filename.lower()
    data = file_data.read()

    # PDF
    if name.endswith(".pdf"):
        reader = PdfReader(BytesIO(data))
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return "\n".join(parts)

    # DOCX
    if name.endswith(".docx"):
        doc = Document(BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)

    # TXT
    return data.decode("utf-8", errors="ignore")


def add_files_to_material_store(files: List):
    """
    Lisää KERRALLAAN VAIN YHDEN tiedoston materiaaliksi.
    Uusi tiedosto LISÄTÄÄN listaan.
    (Max-määrän rajaaminen esim. 3 tiedostoon voidaan toteuttaa tässä.)
    """
    if not files:
        return

    f = files[0]  # vain ensimmäinen huomioidaan
    text = extract_text(f, f.name)

    store = load_material_store()
    file_list = store.get("files", [])

    if text and text.strip():
        normalized = normalize_whitespace(text)
        original_len = len(normalized)

        truncated = False
        if original_len > MAX_MATERIAL_CHARS:
            normalized = normalized[:MAX_MATERIAL_CHARS]
            truncated = True

        new_entry = {
            "id": str(uuid.uuid4()),
            "name": f.name,
            "text": normalized,
            "original_length": original_len,
            "used_length": len(normalized),
            "truncated": truncated,
            "enabled": True,  # oletuksena mukana käytössä
        }

        file_list.append(new_entry)

        # Jos haluat max 3 tiedostoa, voit katkaista listan tähän tyyliin:
        # MAX_FILES = 3
        # if len(file_list) > MAX_FILES:
        #     file_list = file_list[-MAX_FILES:]

        store["files"] = file_list

    save_material_store(store)


def get_material_text() -> str:
    """
    Palauttaa yhdistetyn tekstin KAIKISTA käytössä (enabled=True) olevista tiedostoista.
    Jos yhtään ei ole käytössä, palauttaa tyhjän merkkijonon.
    Jokaisen tiedoston eteen lisätään lähdeteksti.
    """
    store = load_material_store()
    files = store.get("files", [])
    active_files = [f for f in files if f.get("enabled", True)]

    if not active_files:
        return ""

    parts = []
    for f in active_files:
        name = f.get("name", "materiaali")
        text = f.get("text", "")
        parts.append(f"--- [Lähde: {name}] ---\n{text}")

    return "\n\n".join(parts)


def has_materials() -> bool:
    """
    Onko varastossa YHTÄÄN tiedostoa, riippumatta enabled-statuksesta.
    """
    store = load_material_store()
    return bool(store.get("files"))


def get_material_files() -> List[str]:
    """
    Palauttaa listan kaikkien tallennettujen tiedostojen nimistä.
    (Ennen palautti 0 tai 1 nimen; nyt voi olla useampi.)
    """
    store = load_material_store()
    return [f.get("name", "materiaali") for f in store.get("files", [])]


def clear_material_store():
    """
    Tyhjentää KAIKKI materiaalit.
    """
    save_material_store(_empty_store())


def remove_file_from_material_store(filename: str):
    """
    Poistaa materiaalitiedoston nimen perusteella.
    Jos samalla nimellä on useampi, poistaa kaikki ne.
    """
    store = load_material_store()
    files = store.get("files", [])
    files = [f for f in files if f.get("name") != filename]
    store["files"] = files
    save_material_store(store)


def set_file_enabled(filename: str, enabled: bool):
    """
    Asettaa tiedoston enabled-statuksen nimen perusteella.
    Jos samalla nimellä on useita, muuttaa kaikkia.
    (Tarvittaessa voi vaihtaa id-pohjaiseen valintaan.)
    """
    store = load_material_store()
    changed = False
    for f in store.get("files", []):
        if f.get("name") == filename:
            f["enabled"] = enabled
            changed = True
    if changed:
        save_material_store(store)


def list_material_entries() -> List[Dict[str, Any]]:
    """
    Palauttaa koko tiedostolistan metatietoineen UI:ta varten.
    [
      {
        "id": str,
        "name": str,
        "enabled": bool,
        "original_length": int,
        "used_length": int,
        "truncated": bool,
      },
      ...
    ]
    """
    store = load_material_store()
    files = store.get("files", [])
    entries = []
    for f in files:
        entries.append(
            {
                "id": f.get("id"),
                "name": f.get("name"),
                "enabled": f.get("enabled", True),
                "original_length": f.get("original_length"),
                "used_length": f.get("used_length"),
                "truncated": f.get("truncated", False),
            }
        )
    return entries


def get_material_truncation_info():
    """
    Palauttaa tiedon ENSIMMÄISESTÄ käytössä olevasta tiedostosta, jota on truncateattu.
    (Taaksepäinyhteensopiva aiemman rajapinnan kanssa.)
    """
    store = load_material_store()
    files = store.get("files", [])

    for f in files:
        if f.get("enabled", True) and f.get("truncated"):
            return {
                "original_length": f.get("original_length"),
                "used_length": f.get("used_length"),
            }

    return None
