# Thaalia – AI Study Helper (Streamlit + RAG)

Thaalia on Streamlit-sovellus avuksi tenttiin harjoitteluun. Sovelluksessa voi:
- keskustella tekoälyn kanssa kurssimateriaalin pohjalta (RAG: ChromaDB + embeddings)
- tiivistää kurssimateriaalia (RAG: ChromaDB + embeddings)
- tallentaa tiivistelmän muistiinpanoksi tekstitiedostoon (function calling)
- pelata monivalintapeliä kurssimateriaalista, jossa kysymykset ovat tekoälyn generoimia.

## Teknologiat
- Python 3.12+
- Streamlit
- Google Gemini (google-generativeai)
- ChromaDB (PersistentClient)
- sentence-transformers (multilingual MiniLM)

## Kansion rakenne
- app.py – Streamlit UI
- backend/ – sovelluslogiikka (chat, summarize, game, chroma_store, materials, notes, jne.)
- data/ – tallennettava data (materiaalit, leaderboard, muistiinpanot, sovellus luo nämä, kun niihin tulee tallennettavaa)
- .chroma/ – ChromaDB:n paikallinen persistent storage (luodaan ajossa)
- requirements.txt

## Käyttöönotto paikallisesti

### 1) Luo virtuaaliympäristö ja asenna riippuvuudet

```bash
python -m venv venv
```

Windows:
```bash
venv\Scripts\activate
```

macOS / Linux:
```bash
source venv/bin/activate
```

```bash
pip install -r requirements.txt
```
### 2) API-avain

Luo API-avain Google AI Studiossa ja lisää se ympäristömuuttujaan:
```bash
GEMINI_API_KEY="YOUR_KEY"
```

(Vaihtoehtoisesti voit käyttää GOOGLE_API_KEY-muuttujaa.)

### 3) Aja sovellus Streamlitissä
```bash
streamlit run app.py
```

Avaa selain: http://localhost:8501

### Docker-ajaminen

Sovellus tarvitsee Google Gemini -API-avaimen ympäristömuuttujaan GEMINI_API_KEY tai GOOGLE_API_KEY.
Avain ei kuulu projektiin eikä GitHubiin.

### 1) Kloonaa projekti ja siirry kansioon
```bash
git clone <repo_url>
cd <repo_kansio>
```

### 2) Aseta API-avain ja käynnistä (valitse oma käyttöjärjestelmä)

Windows (PowerShell):
```bash
$env:GEMINI_API_KEY="OMA_AVAIN"
docker compose up --build
```

Windows (CMD):
```bash
set GEMINI_API_KEY=OMA_AVAIN
docker compose up --build
```

macOS / Linux:
```bash
export GEMINI_API_KEY="OMA_AVAIN"
docker compose up --build
```

### 3) Avaa sovellus selaimessa

Avaa: http://localhost:8501

Pysäytys

Paina terminaalissa Ctrl + C ja tarvittaessa aja:
```bash
docker compose down
```