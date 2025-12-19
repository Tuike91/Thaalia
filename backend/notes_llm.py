from .genai_client import generate_with_tools
from .chat import build_system_prompt
from .notes import save_note_to_file

def create_note_via_llm(topic: str, summary: str) -> str:
    """
    Pyytää mallia tekemään otsikon ja muistiinpanotekstin tiivistelmästä
    ja käyttää function callingia (save_note) otsikon ja sisällön tuottamiseen.
    Palauttaa tiedoston polun.
    """
    system_prompt = build_system_prompt("summary")

    user_prompt = f"""
    Käyttäjä on pyytänyt tiivistelmän aiheesta: {topic}

    Tässä on tiivistelmä, jonka halutaan tallentaa muistiinpanona:

    \"\"\"{summary}\"\"\"

    Tehtäväsi:
    1. Muodosta lyhyt, selkeä otsikko muistiinpanolle.
    2. Tee siisti muistiinpanoteksti (voit hieman muotoilla tiivistelmää).
    3. Kutsu funktiota save_note otsikon ja muistiinpanotekstin kanssa.
    Älä kirjoita muistiinpanoa suoraan vastaukseen, vaan käytä funktiokutsua.
    """

    tools = [
        {
            "function_declarations": [
                {
                    "name": "save_note",
                    "description": "Tallenna muistiinpano otsikolla ja sisällöllä.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        "required": ["title", "content"],
                    },
                }
            ]
        }
    ]

    response = generate_with_tools(system_prompt, user_prompt, tools)

    # etsitään function_call
    fc_args = None
    try:
        for candidate in getattr(response, "candidates", []):
            content = getattr(candidate, "content", None)
            if not content:
                continue
            for part in getattr(content, "parts", []):
                fc = getattr(part, "function_call", None)
                if fc is not None and fc.name == "save_note":
                    fc_args = fc.args
                    break
            if fc_args is not None:
                break
    except Exception:
        fc_args = None

    # Debug: näet käyttääkö se oikeasti function callingia
    # print("Muistiinpano – function calling käytössä:", fc_args is not None)

    # Jos function calling onnistui:
    if fc_args is not None:
        title = fc_args.get("title", topic or "Muistiinpano")
        content = fc_args.get("content", summary)
        path = save_note_to_file(title, content)
        return path

    # Fallback: jos jostain syystä ei tullut function callia
    
    path = save_note_to_file(topic or "Muistiinpano", summary)
    return path
