# backend/chat.py

from typing import List, Dict
from .config import SIMILARITY_THRESHOLD
from .materials import get_material_text
from .genai_client import generate_chat_response
from .chroma_store import query_similar_chunks
import re


def build_system_prompt(mode: str, user_name: str | None = None) -> str:
    """
    Yhteinen system-prompt kaikille toiminnoille.
    mode:
      - "chat"     → keskustelu, saa käyttää käyttäjän nimeä
      - "summary"  → tiivistys, ei käytä nimeä
      - "game"     → peli, ei käytä nimeä eikä puhuttele käyttäjää
    """

    base_prompt = """
    Sinä olet Thaalia, ystävällinen ja selkeä tenttiin harjoitteluapuri.
    Puhut sujuvaa ja ymmärrettävää suomea.
    Vastaa aina ytimekkäästi mutta tarvittaessa tarkasti.

    Perusta vastauksesi ensisijaisesti alla olevaan kurssimateriaaliin.
    Aloita vastauksesi aina yhdellä lauseella, jossa kerrot,
    perustuuko vastaus kurssimateriaaliin vai yleiseen tietoon:

    - Jos aihe löytyy selvästi kurssimateriaalista, kirjoita ensimmäiselle riville:
    "Tämä perustuu kurssimateriaaliin." Sano asiasta kerran JOKAISEN vastauksen alussa.


    - Jos aihetta ei löydy kurssimateriaalista, kirjoita ensimmäiselle riville:
    "Tätä ei löytynyt kurssimateriaalista, joten vastaan yleisen tiedon perusteella."
    Sano asiasta kerran JOKAISEN vastauksen alussa.

    Jos vastauksesi on pelkkä tervehdys, kuittaus tai täsmennyspyyntö,
    älä aloita vastausta maininnalla kurssimateriaalista tai yleisestä tiedosta.

    """

    if mode == "chat":
        extra = """
        Keskustelet käyttäjän kanssa.
        Jos tämä on keskustelun ENSIMMÄINEN vastaus:
        - Aloita lyhyellä tervehdyksellä ja mainitse käyttäjän nimi

        Muissa vastauksissa:
        - Älä aloita tervehdyksellä
        - Käytä käyttäjän nimeä vain tarvittaessa, älä joka vastauksessa

        Ole vuorovaikutteinen:
        - Esitä tarvittaessa tarkentavia kysymyksiä.
        - Jos käyttäjän viesti on EPÄSELVÄ tai HYVIN LYHYT, tai selkeästi
        tervehdys eikä varsinainen kysymys, niin
        pyydä täsmennystä, ennen kuin alat selittää laajasti.
        -Älä pidä monologia, vaan etene keskustelunomaisesti.
        """

    elif mode == "summary":
        extra = """
        Toimit tiivistelmäapuna.
        Älä käytä käyttäjän nimeä.
        Tee selkeitä, loogisia kappaleita ja keskity olennaiseen.
        """
    elif mode == "game":
        extra = """
        Laadit monivalintakysymyksiä ja vihjeitä kurssimateriaalista.
        Älä käytä käyttäjän nimeä.
        Älä puhuttele käyttäjää.
        Kirjoita neutraalisti (esim. "Kurssimateriaalissa kerrotaan, että...").
        """
    else:
        extra = ""

    return base_prompt + "\n" + extra


_SMALL_TALK = {
    "hei", "heippa", "terve", "moi", "moikka", "hello",
    "ok", "okei", "joo", "jes", "kiitos", "thanks",
    "hmm", "hm", "lol", "haha", "heimoi"
}

def normalize_message(msg: str) -> str:
    s = msg.strip().lower()
    if not s:
        return s
    # poista toistuvat kirjaimet: heii -> hei
    out = []
    prev = ""
    for c in s:
        if c != prev:
            out.append(c)
        prev = c
    return "".join(out)

def is_small_talk(msg: str) -> bool:
    s = normalize_message(msg)
    if not s:
        return True
    if s in _SMALL_TALK:
        return True
    # pelkät emojit/merkit
    if re.fullmatch(r"[\W_]+", s):
        return True
    # hyvin lyhyt “kuittaus”
    if len(s) <= 4 and s.isalpha() and "?" not in s:
        return True
    return False


def chat_with_thaalia(
    user_name: str,
    user_message: str,
    history: List[Dict[str, str]],
) -> tuple[str, bool, str]:
    """
    Keskustelufunktio. Palauttaa (vastaus, found_flag, käytetty_konteksti).

    found_flag = True  → vastaus perustui kurssimateriaaliin
    found_flag = False → vastausta ei löytynyt selvästi materiaalista
    """

    material = get_material_text()

    if is_small_talk(user_message):
        system_prompt = build_system_prompt("chat", user_name)
        user_prompt = f"""
        Käyttäjän viesti: {user_message}

        Tämä on tervehdys/kuittaus eikä varsinainen kurssikysymys.
        Vastaa lyhyesti ja ystävällisesti.
        Pyydä käyttäjää esittämään kurssiin liittyvä kysymys (tai kertomaan mitä haluaa tehdä).
        Älä käytä kurssimateriaalin katkelmia tässä vastauksessa.
        """
        answer = generate_chat_response(system_prompt, user_prompt)
        return answer, False, ""

    # Haetaan Chromasta kysymystä lähimpänä olevat tekstipalat (RAG)
    material_context = ""
    if material.strip():
        relevant_chunks = query_similar_chunks(user_message, top_k=3)
        if relevant_chunks:
            material_context = "\n\n---\n\n".join(relevant_chunks)


    system_prompt = build_system_prompt("chat", user_name)

    # Onko Thaalia jo vastannut aiemmin? → käytetään tähän tervehdysohjeessa
    has_assistant_before = sum(1 for m in history if m["role"] == "assistant") >= 1


    if has_assistant_before:
        greeting_instruction = (
            "Tämä EI ole ensimmäinen vastauksesi tässä keskustelussa. "
            "Älä enää aloita vastausta tervehdyksellä (esim. 'Hei'), "
            "vaan jatka suoraan asiaan. Voit käyttää käyttäjän nimeä vain, "
            "jos se on sisällön kannalta luontevaa mutta älä käytä sitä jokaisen vastauksen alussa."
        )
    else:
        greeting_instruction = (
            "Tämä on ENSIMMÄINEN vastauksesi tässä keskustelussa. "
            f"Aloita vastauksesi AINA tervehdyksellä SEKÄ käyttäjän nimellä näin: 'Hei {user_name}!'. "
            "Sen jälkeen jatka heti kysymykseen."
        )

    # Muodostetaan yksinkertainen keskusteluhistoria tekstinä
    history_lines = []
    for msg in history:
        role = "Käyttäjä" if msg["role"] == "user" else "Thaalia"
        history_lines.append(f"{role}: {msg['content']}")
    history_text = "\n".join(history_lines)

    context_block = (
        material_context
        if material_context.strip()
        else "(Ei relevantteja otteita kurssimateriaalista.)"
    )


    user_prompt = f"""
Käyttäjän viimeisin viesti:
{user_message}

Aiempi keskustelu:
{history_text}

Ohje keskustelun vaiheesta:
{greeting_instruction}

Alla on KURSSIMATERIAALISTA haettu muutama kysymyksen kannalta
relevantti ote (ChromaDB-vektorihakua käyttäen). Perusta vastauksesi
ensisijaisesti näihin:

{context_block}
"""

    answer = generate_chat_response(system_prompt, user_prompt)

    # Tarkistetaan, ilmoittiko malli itse ettei vastausta löytynyt materiaalista
    marker = "Tätä ei löytynyt kurssimateriaalista"
    found_in_material = marker.lower() not in answer.lower()


    return answer, found_in_material, material_context