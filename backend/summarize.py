from typing import Tuple

from .materials import get_material_text
from .genai_client import generate_chat_response
from .chat import build_system_prompt
from .chroma_store import query_similar_chunks


def summarize_from_material(
    user_name: str,
    topic: str
) -> Tuple[str, bool, str]:

    material = get_material_text()
    if not material.strip():
        system = """
        Olet avulias tiivistelmäapuri. Tee selkeitä, suomenkielisiä
        tiivistelmiä pyydetyistä aiheista. Jos aihe on liian laaja tai
        epäselvä, rajaa järkevästi.
        """
        user_prompt = f"Tee lyhyt tiivistelmä aiheesta: {topic}"
        summary = generate_chat_response(system, user_prompt)
        return summary, False, ""

    # Haetaan Chromasta aiheen kannalta relevantit pätkät
    material_context = ""
    if material.strip():
        relevant_chunks = query_similar_chunks(topic, top_k=4)
        if relevant_chunks:
            material_context = "\n\n---\n\n".join(relevant_chunks)


    system_prompt = build_system_prompt("summary")

    context_block = (
        material_context
        if material_context.strip()
        else "(Ei relevantteja otteita kurssimateriaalista.)"
    )


    user_prompt = f"""
    Käyttäjä haluaa tiivistelmän seuraavasta aiheesta:

    Aihe: {topic}

    Alla on KURSSIMATERIAALISTA haettuja aiheen kannalta relevantteja otteita
    (ChromaDB-vektorihakua käyttäen). Käytä ensisijaisesti näitä.

    Aloita tiivistelmä aina yhdellä lauseella, jossa kerrot,
    perustuuko tiivistelmä kurssimateriaalin vai yleiseen tietoon:

    - Jos aihe löytyy selvästi kurssimateriaalista, kirjoita ensimmäiselle riville:
      "Tämä perustuu kurssimateriaaliin."
    - Jos aihetta ei löydy kurssimateriaalista, kirjoita ensimmäiselle riville:
      "Tätä ei löytynyt kurssimateriaalista, joten vastaan yleisen tiedon perusteella."

    Kurssimateriaali (relevantit osat):
    {context_block}
    """

    summary = generate_chat_response(system_prompt, user_prompt)

    marker = "Tätä ei löytynyt kurssimateriaalista"
    found = marker.lower() not in summary.lower()

    return summary, found, material_context
