# backend/game.py
from dataclasses import dataclass
from typing import Dict, Any, List

from .chat import build_system_prompt
from .materials import get_material_text
from .genai_client import generate_chat_response
from .chroma_store import query_similar_chunks
from .config import CHUNK_SIZE, CHUNK_OVERLAP
import random

@dataclass
class GeneratedQuestion:
    question: str
    options: List[str]
    correct_index: int
    explanation: str


def _split_into_chunks_for_game(text: str) -> List[str]:
    """
    Pilkkoo tekstin päällekkäisiin pätkiin (chunks) peliä varten.
    Käytetään samaa CHUNK_SIZE / CHUNK_OVERLAP -logiikkaa kuin Chroma-indeksoinnissa,
    mutta ilman Chromaa.
    """
    text = text.strip()
    if not text:
        return []

    chunks: List[str] = []
    step = max(1, CHUNK_SIZE - CHUNK_OVERLAP)

    for start in range(0, len(text), step):
        end = start + CHUNK_SIZE
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

    return chunks


def get_material_context(topic_hint: str, material: str) -> str:
    """
    Pelissä ei tarvitse hakea 'relevanttia' pätkää kyselyn perusteella, koska käyttäjä ei kysy mitään.
    Haluan, että KAIKKI materiaalin chunkit voivat päätyä kysymysten pohjaksi.
    Siksi valitaan satunnainen chunk koko tekstistä.
    Jos topic_hint on annettu, yritetään ensin löytää siihen liittyvä chunk.
    """
    material = material.strip()
    if not material:
        return ""

    chunks = _split_into_chunks_for_game(material)
    if not chunks:
        return material

    # Jos topic_hint on annettu, suositaan chunkkeja joissa se esiintyy
    if topic_hint:
        topic_chunks = [
            c for c in chunks
            if topic_hint.lower() in c.lower()
        ]
        if topic_chunks:
            return random.choice(topic_chunks)

    # Perustapaus: täysin satunnainen chunk koko materiaalista
    return random.choice(chunks)

def _get_random_context_for_game(material: str) -> str:
    """
    Satunnainen moodi: valitaan mikä tahansa chunk materiaalista.
    """
    material = material.strip()
    if not material:
        return ""

    chunks = _split_into_chunks_for_game(material)
    if not chunks:
        return material

    return random.choice(chunks)


def _get_tailored_context_for_game(topic_hint: str, material: str) -> tuple[str, bool]:
    """
    Räätälöity moodi: käytetään käyttäjän antamaa aihetta ja Chromaa.
    Palauttaa (context, found) jossa:
      - context = löytynyt materiaalipätkä tai tyhjä merkkijono
      - found = True jos aiheeseen liittyvä konteksti löytyi, muuten False
    """
    material = material.strip()
    if not material:
        return "", False

    topic_hint = topic_hint.strip()
    if not topic_hint:
        # käyttäjä ei antanut aihetta ollenkaan
        return "", False

    # 1) Kokeillaan Chromaa: semanttinen haku käyttäjän aiheen perusteella
    relevant_chunks = query_similar_chunks(topic_hint, top_k=5)
    if relevant_chunks:
        return random.choice(relevant_chunks), True

    # 2) Fallback: etsitään tekstiä joka sisältää aiheen sanat sellaisenaan
    chunks = _split_into_chunks_for_game(material)
    lowered = topic_hint.lower()
    topic_chunks = [c for c in chunks if lowered in c.lower()]
    if topic_chunks:
        return random.choice(topic_chunks), True

    # 3) Mitään ei löytynyt
    return "", False


def get_game_material_context(mode: str, topic_hint: str, material: str) -> tuple[str, bool]:
    """
    Pelin käyttämä kontekstin valinta.

    mode:
      - "random"       → satunnainen kohta materiaalista
      - "tailored"     → räätälöity: etsitään aiheeseen liittyvä kohta
      - "räätälöity"   → sama kuin "tailored" (suomenkielinen alias)

    Palauttaa (context, found):
      - context = pätkä materiaalia, jota käytetään kysymyksen pohjana
      - found = False vain jos räätälöidyssä moodissa EI löytynyt aiheeseen liittyvää kohtaa
    """
    mode = (mode or "random").lower()

    if mode in ("tailored", "räätälöity"):
        return _get_tailored_context_for_game(topic_hint, material)
    else:
        # satunnainen moodi: koska koko materiaali on käytössä, found=True jos materiaali ei ole tyhjä
        ctx = _get_random_context_for_game(material)
        return ctx, bool(ctx.strip())

def build_question_prompt(material_context: str, topic_hint: str) -> str:
    """
    Rakentaa käyttäjäpromptin kysymyksen generointia varten.
    """
    if topic_hint:
        extra = f"Aiheeseen liittyvä vihje: {topic_hint}\n"
    else:
        extra = ""

    user_prompt = f"""
Laadi yksi monivalintakysymys ALLA olevasta kurssimateriaalista.

TÄRKEÄÄ:
- ÄLÄ kysy samaa kysymystä monta kertaa peräkkäin.
- ÄLÄ käytä käyttäjän nimimerkkiä tai mitään oikeaa henkilön nimeä.
- Älä muodosta kysymystä tyyliin "Käyttäjä on kiinnostunut...", vaan kirjoita neutraalisti.
- Kirjoita neutraalisti, esimerkiksi:
  - "Kurssimateriaalissa kerrotaan, että..."
  - "Kurssimateriaalin mukaan..."

Kysymyksen tulee testata ymmärrystä, ei pelkkää ulkoa muistamista.

Palauta vastauksesi TÄSMÄLLEEN seuraavassa muodossa (älä lisää mitään muuta tekstiä):

KYSYMYS: <kysymys>
A) <vaihtoehto A>
B) <vaihtoehto B>
C) <vaihtoehto C>
D) <vaihtoehto D>
OIKEA: <A/B/C/D>
SELITYS: <Lyhyt selitys miksi tämä vastaus on oikea>

{extra}
KURSSIMATERIAALI (ote materiaalista):

\"\"\"
{material_context}
\"\"\"
"""
    return user_prompt


def parse_question_response(raw: str) -> GeneratedQuestion:
    """
    Parsii mallin raakavastauksen rakenteiseksi GeneratedQuestion-olioksi.
    """
    lines = [l.strip() for l in raw.splitlines() if l.strip()]

    question = ""
    options: List[str] = []
    correct_letter = "A"
    explanation = ""

    for line in lines:
        if line.startswith("KYSYMYS:"):
            question = line.replace("KYSYMYS:", "").strip()
        elif line.startswith("A)"):
            options.append(line[2:].strip())
        elif line.startswith("B)"):
            options.append(line[2:].strip())
        elif line.startswith("C)"):
            options.append(line[2:].strip())
        elif line.startswith("D)"):
            options.append(line[2:].strip())
        elif line.startswith("OIKEA:"):
            correct_letter = line.replace("OIKEA:", "").strip().upper()
        elif line.startswith("SELITYS:"):
            explanation = line.replace("SELITYS:", "").strip()

    letter_to_index = {"A": 0, "B": 1, "C": 2, "D": 3}
    correct_index = letter_to_index.get(correct_letter, 0)

    # Varmistetaan, että listassa on aina neljä vaihtoehtoa
    while len(options) < 4:
        options.append("")

    return GeneratedQuestion(
        question=question,
        options=options,
        correct_index=correct_index,
        explanation=explanation,
    )


def generate_question_from_material(
    user_name: str,
    mode: str = "random",
    topic_hint: str = "",
) -> Dict[str, Any]:
    """
    Luo yhden monivalintakysymyksen kurssimateriaalin pohjalta.

    mode:
      - "random"     → satunnainen kysymys mistä tahansa kohtaa materiaalista
      - "tailored"   → räätälöity kysymys käyttäjän antaman aiheen perusteella

    Palauttaa dict:
    {
      "question": str,
      "options": ["A...", "B...", "C...", "D..."],
      "correct_index": int,
      "explanation": str,
      "not_found": bool (vain räätälöidyssä moodissa, kun aihetta ei löydy)
    }
    """

    material = get_material_text()

    # Jos materiaalia ei ole, palautetaan tyhjä kysymys
    if not material.strip():
        return {
            "question": "",
            "options": [],
            "correct_index": 0,
            "explanation": "",
            "not_found": False,
        }

    system_prompt = build_system_prompt("game")

    # 1) Hae pelin materiaalikonteksti moodin mukaan
    material_context, found = get_game_material_context(mode, topic_hint, material)

    # Jos räätälöity moodi eikä löytynyt mitään, kerrotaan siitä pelille eksplisiittisesti
    if mode.lower() in ("tailored", "räätälöity") and not found:
        return {
            "question": "",
            "options": [],
            "correct_index": 0,
            "explanation": "",
            "not_found": True,
        }

    # 2) Rakenna käyttäjäprompt
    user_prompt = build_question_prompt(material_context, topic_hint)

    # 3) Kutsu mallia
    raw = generate_chat_response(system_prompt, user_prompt)

    # 4) Parsitaan tulos GeneratedQuestion-olioksi
    parsed = parse_question_response(raw)

    # 5) Palautetaan dict
    return {
        "question": parsed.question,
        "options": parsed.options,
        "correct_index": parsed.correct_index,
        "explanation": parsed.explanation,
        "not_found": False,
    }


def generate_hint(user_name: str, question: str, options: List[str]) -> str:
    
    material = get_material_text()
    material_context = get_material_context(question, material)

    system_prompt = build_system_prompt("game")

    choices = "\n".join([f"- {opt}" for opt in options])

    user_prompt = f"""
Anna lyhyt vihje seuraavaan monivalintakysymykseen paljastamatta suoraan oikeaa vastausta.
Vihjeen tulee olla kuitenkin sellainen, että sen perusteella on mahdollista päätellä vastaus.

Älä mainitse käyttäjän nimeä, kirjoita neutraalisti (esim. "Kurssimateriaalissa..." eikä "Tuike...").

KYSYMYS:
{question}

VAIHTOEHDOT:
{choices}

Relevantti ote kurssimateriaalista (haettu ChromaDB:stä):

\"\"\"
{material_context}
\"\"\"
"""

    return generate_chat_response(system_prompt, user_prompt)