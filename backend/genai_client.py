import google.generativeai as genai
from .config import GOOGLE_API_KEY, GENAI_MODEL_NAME

genai.configure(api_key=GOOGLE_API_KEY)

def generate_chat_response(system_prompt: str, user_prompt: str) -> str:
    """
    Yksinkertainen apufunktio: luo yhden vastauksen.

    Huom: Gemini v1beta ei enää hyväksy 'system'-roolia viestilistassa,
    joten annetaan system_prompt parametrina system_instruction-kenttään
    ja lähetetään käyttäjän sisältö pelkkänä tekstinä.
    """
    model = genai.GenerativeModel(
        model_name=GENAI_MODEL_NAME,
        system_instruction=system_prompt,
    )

    response = model.generate_content(user_prompt)
    return (response.text or "").strip()


def generate_chat_with_history(system_prompt: str, messages):
    """
    Jos joskus haluat käyttää keskusteluhistoriaa, rakennetaan se
    yhtenä tekstipromptina (ei rooleja).

    messages: lista dicttejä: {"role": "user"|"assistant", "content": "teksti"}
    """
    # Muodostetaan ihmislukuisempi historia-teksti
    convo_lines = []
    for m in messages:
        if m["role"] == "user":
            prefix = "Käyttäjä:"
        else:
            prefix = "Thaalia:"
        convo_lines.append(f"{prefix} {m['content']}")

    convo_text = "\n".join(convo_lines) + "\n\nThaalian seuraava vastaus:"

    model = genai.GenerativeModel(
        model_name=GENAI_MODEL_NAME,
        system_instruction=system_prompt,
    )

    response = model.generate_content(convo_text)
    return (response.text or "").strip()




def generate_with_tools(system_prompt: str, user_prompt: str, tools: list[dict]):
    """
    Kutsuu Geminiä niin, että malli voi käyttää function callingia.
    Palauttaa koko response-olion (ei pelkkää tekstiä).
    """
    model = genai.GenerativeModel(
        model_name=GENAI_MODEL_NAME,
        system_instruction=system_prompt,
        tools=tools,
    )

    return model.generate_content(user_prompt)
