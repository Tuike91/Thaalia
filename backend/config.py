import os
import os.path

GOOGLE_API_KEY = (
    os.environ.get("GEMINI_API_KEY")
    or os.environ.get("GOOGLE_API_KEY")
)

if not GOOGLE_API_KEY:
    raise RuntimeError(
        "API-avain puuttuu. Aseta GEMINI_API_KEY tai GOOGLE_API_KEY "
        "ympäristömuuttujaan ennen sovelluksen ajoa."
    )

GENAI_MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

DATA_DIR = "data"
MATERIALS_PATH = os.path.join(DATA_DIR, "materials.pkl")
LEADERBOARD_PATH = os.path.join(DATA_DIR, "leaderboard.json")

MAX_MATERIAL_CHARS = int(os.environ.get("MAX_MATERIAL_CHARS", "20000"))

CHUNK_SIZE = 800
CHUNK_OVERLAP = 200
NUM_RELEVANT_CHUNKS = 5
SIMILARITY_THRESHOLD = 0.65 #jatkokehitystä varten valmiina
