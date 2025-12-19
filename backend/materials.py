import os
import pickle
from typing import List, Dict, Any
from io import BytesIO

from PyPDF2 import PdfReader
from docx import Document

from .utils import ensure_data_dir, normalize_whitespace
from .config import MATERIALS_PATH


def load_material_store() -> Dict[str, Any]:
    """
    Materiaalivaraston rakenne:
    {
      "file": {
        "name": str,
        "text": str,
      } | None
    }
    """
    if not os.path.exists(MATERIALS_PATH):
        return {"file": None}
    with open(MATERIALS_PATH, "rb") as f:
        return pickle.load(f)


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
    Uusi tiedosto korvaa aiemman materiaalin kokonaan.
    Jos listassa on useampi tiedosto, otetaan ensimmäinen.
    """
    if not files:
        return

    f = files[0]  # vain ensimmäinen huomioidaan
    text = extract_text(f, f.name)

    store = {
        "file": None
    }

    from .config import MAX_MATERIAL_CHARS

    if text and text.strip():
        normalized = normalize_whitespace(text)
        original_len = len(normalized)

        truncated = False
        if original_len > MAX_MATERIAL_CHARS:
            normalized = normalized[:MAX_MATERIAL_CHARS]
            truncated = True

        store["file"] = {
            "name": f.name,
            "text": normalized,
            "original_length": original_len,
            "used_length": len(normalized),
            "truncated": truncated,
        }

    save_material_store(store)


def get_material_text() -> str:
    """
    Palauttaa aktiivisen materiaalitiedoston tekstin (tai tyhjän merkkijonon).
    """
    store = load_material_store()
    file_entry = store.get("file")
    if not file_entry:
        return ""
    name = file_entry["name"]
    text = file_entry["text"]
    return f"--- [Lähde: {name}] ---\n{text}"


def has_materials() -> bool:
    store = load_material_store()
    return store.get("file") is not None


def get_material_files() -> List[str]:
    """
    Palauttaa listan, jossa on 0 tai 1 tiedostonimi.
    Pidetään tämä rajapinta samana, jotta muu koodi toimii.
    """
    store = load_material_store()
    file_entry = store.get("file")
    if not file_entry:
        return []
    return [file_entry["name"]]


def clear_material_store():
    """
    Tyhjentää aktiivisen materiaalin.
    """
    save_material_store({"file": None})


def remove_file_from_material_store(filename: str):
    """
    Poistaa materiaalin, jos sen nimi täsmää.
    (Koska materiaali on vain yksi tiedosto, tämä on sama kuin clear, jos nimet osuvat.)
    """
    store = load_material_store()
    file_entry = store.get("file")
    if file_entry and file_entry["name"] == filename:
        save_material_store({"file": None})

def get_material_truncation_info():
    store = load_material_store()
    file_entry = store.get("file")
    if not file_entry:
        return None

    if file_entry.get("truncated"):
        return {
            "original_length": file_entry.get("original_length"),
            "used_length": file_entry.get("used_length"),
        }

    return None
