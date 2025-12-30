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

## Sovelluksen toiminta lyhyesti:
Sovellus hyödyntää RAG-mallia (Retrieval-Augmented Generation), eli tekoälyn vastaukset perustuvat käyttäjän lataamaan kurssimateriaaliin.
Peli hyödyntää RAG-hakua räätälöidyssä moodissa, jossa konteksti haetaan semanttisesti ChromaDB:stä aiheen perusteella. Satunnaismoodissa kysymykset muodostetaan satunnaisista materiaalichunkeista ilman semanttista rajausta.
<br>Tarkoitus on siis hyödyntää kielimallia yhdessä käyttäjän oman materiaalin kanssa, jotta vastaukset ovat oikeaan sisältöön sidottuja ja oppimisen kannalta hyödyllisiä.

### 1️⃣ Materiaalin lataus
- Käyttäjä voi ladata sovellukseen useita PDF-, DOCX- tai TXT-tiedostoja. 
- Teksti normalisoidaan ja tarvittaessa katkaistaan maksimipituuteen (20 000 merkkiä per tiedosto), jotta kokonaisvolyymi pysyy hallittuna.

### 2️⃣ Vektori-indeksointi
- Käytössä olevat tiedostot yhdistetään tekstiksi.
- Teksti muutetaan embeddingeiksi (sentence-transformers MiniLM).
- Vektorit tallennetaan ChromaDB:hen.
- Kun materiaaleja lisätään, poistetaan tai otetaan käyttöön/pois käytöstä, indeksi päivittyy automaattisesti.

### 3️⃣ Tiedonhaku
Sovellus hakee vastauksia RAG-periaatteella:

- käyttäjän kysymys → embedding
- ChromaDB palauttaa semanttisesti lähimmät tekstilohkot
- lohkot syötetään tekoälylle kontekstiksi

### 4️⃣ Generointi
Google Geminin mallit tuottavat:

- keskusteluvastaukset
- tiivistykset
- monivalintapelikysymykset
<br>Peli voi toimia satunnaisesti koko materiaalista tai käyttäjän antaman aihepiirin perusteella.

### 5️⃣ Tallennus
- Muistiinpanot voidaan tallentaa tekstitiedostoiksi (function calling).
- Peli tallentaa pistetiedot leaderboardiin, joka säilyy sovelluksen omassa datakansiossa.

Huom! Docker-versiossa data säilyy vain kontin elinkaaren ajan.


## Käyttöönotto paikallisesti

Sovellus tarvitsee Google Gemini -API-avaimen ympäristömuuttujaan GEMINI_API_KEY tai GOOGLE_API_KEY.
Avain ei kuulu projektiin eikä GitHubiin. Luo avain Google AI Studiossa.

### 1) Kloonaa projekti ja avaa esimerkiksi VSCodessa

```bash
git clone <repo_url>
```
### 2) Luo virtuaaliympäristö ja asenna riippuvuudet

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

Riippuvuuksien asennus:
```bash
pip install -r requirements.txt
```
### 3) API-avain

Luo API-avain Google AI Studiossa ja lisää se ympäristömuuttujaan:
```bash
GEMINI_API_KEY="YOUR_KEY"
```

(Vaihtoehtoisesti voit käyttää GOOGLE_API_KEY-muuttujaa.)

### 4) Aja sovellus Streamlitissä
```bash
streamlit run app.py
```

Avaa selain: http://localhost:8501

## Käyttöönotto Dockerilla

Sovellus tarvitsee Google Gemini -API-avaimen ympäristömuuttujaan GEMINI_API_KEY tai GOOGLE_API_KEY.
Avain ei kuulu projektiin eikä GitHubiin. Luo avain Google AI Studiossa.

Docker-versiossa data säilyy vain kontin elinkaaren ajan. Jos haluat tallettaa muistiinpanot pysyvästi, kopioi ne erikseen kontista tai käytä sovellusta ilman Dockeria.


### 1) Kloonaa projekti ja siirry kansioon
```bash
git clone <repo_url>
cd <repo_kansio>
```
### 2) Avaa Docker desktop -sovellus

### 3) Aseta API-avain ja käynnistä (valitse oma käyttöjärjestelmä)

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

### 4) Avaa sovellus selaimessa

Avaa: http://localhost:8501

### Kontin pysäytys

Paina terminaalissa Ctrl + C pysäyttääksesi sovelluksen.

Jos haluat lisäksi sulkea ja poistaa käynnissä olleen kontin, aja:

```bash
docker compose down
```