import streamlit as st

with st.spinner(
    "Ladataan Thaaliaa... "
    "Tämä voi kestää hetken."
):
    from backend.chroma_store import build_index_from_material
    from backend.materials import get_material_text
    from backend.chat import chat_with_thaalia
    from backend.summarize import summarize_from_material
    from backend.game import generate_question_from_material, generate_hint
    from backend.leaderboard import add_score, get_top_scores
    from backend.genai_client import generate_chat_response
    from backend.materials import (
        add_files_to_material_store,
        get_material_files,
        remove_file_from_material_store,
        has_materials,
        list_material_entries,
        set_file_enabled,
    )
    from backend.notes_llm import create_note_via_llm
    from backend.materials import get_material_truncation_info


st.set_page_config(page_title="AI Study Helper - Thaalia", layout="wide")


def init_session_state():
    if "user_name" not in st.session_state:
        st.session_state.user_name = ""
    if "mode" not in st.session_state:
        st.session_state.mode = "Keskustele"
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "game" not in st.session_state:
        st.session_state.game = {
            "active": False,
            "score": 0,
            "current_question": None,
            "hint_used": False,
            "skip_used": False,
            "mode": "random",
            "topic_hint": "",
        }

def get_thaalia_intro() -> str:
    # Staattinen tervehdys – ei tarvita API-kutsua käynnistyksessä
    return "Hei! Olen tenttiin harjoitteluapuri Thaalia. Mikä on nimimerkkisi?"

# -------------------------------------------------------------
# HUOM! Poistin alla olevan dynaamisen tervetulotervehdyksen käytöstä,
# koska se hidasti sovelluksen käynnistystä noin 8 sekuntia ja kokeillessa
# tervehdys pysyi kuitenkin aina samanlaisena.
# -------------------------------------------------------------

# @st.cache_data
# def get_thaalia_intro() -> str:
#     system = """
#     Sinä olet Thaalia, tenttiin harjoitteluapuri.
#     Puhut selkeää ja ystävällistä suomea.
#     """
#     user = """
#     Kirjoita lyhyt yksi- tai kaksilauseinen tervehdys.

#     Vaatimukset:
#     1. Aloita sanalla "Hei!".
#     2. Sano ensin, että olet tenttiin harjoitteluapuri.
#     3. Sano sitten nimesi: Thaalia.
#     4. Lopuksi kysy käyttäjän nimimerkkiä.

#     Esimerkki rakenteesta (älä kopioi sana sanalta):
#     "Hei! Olen tenttiin harjoitteluapuri Thaalia. Mikä on nimimerkkisi?"
#     """

#     return generate_chat_response(system, user)


def show_name_modal():
    st.title("Tervetuloa!")
    intro_text = get_thaalia_intro()
    st.write(intro_text)

    name = st.text_input("Nimimerkkisi:", key="name_input")
    if st.button("Jatka", type="primary"):
        if name.strip():
            st.session_state.user_name = name.strip()
            st.rerun()
        else:
            st.warning("Syötä jokin nimi ennen jatkamista.")


def show_mode_selector():
    st.sidebar.markdown(f"### Hei, {st.session_state.user_name} 👋")
    st.sidebar.write("Valitse mitä haluat tehdä:")

    mode = st.sidebar.radio(
        "Toimintatila",
        ["Keskustele", "Tiivistä tekstiä", "Peli"],
        label_visibility="collapsed",
    )
    st.session_state.mode = mode

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📄 Lataa kurssimateriaalia")
    st.sidebar.write("Voit lisätä PDF-, DOCX- tai tekstimuotoisia tiedostoja.")

    files = st.sidebar.file_uploader(
        "Valitse kurssimateriaalitiedosto (vain yksi kerrallaan):",
        accept_multiple_files=False,
        type=["pdf", "txt", "docx"],
        key=f"uploader_{len(list_material_entries())}"
    )

    st.sidebar.caption(
        "💡 Voit lisätä useamman tiedoston yksi kerrallaan. "
        "Jokaisen tiedoston voi ottaa käyttöön tai poistaa käytöstä myöhemmin."
    )
    st.sidebar.caption(
    "💡 Suositus: enintään noin 5–10 sivun mittainen tai noin 20 000 merkkiä per tiedosto."
)

    # Lisää uusi materiaali
    if st.sidebar.button("Lisää materiaali"):
        if files:
            with st.spinner("Lisätään materiaalia ja päivitetään vektori-indeksi..."):
                # Tallennetaan materiaali varastoon
                add_files_to_material_store([files])

                # Rakennetaan Chroma-indeksi KAIKISTA käytössä olevista materiaaleista
                full_text = get_material_text()
                build_index_from_material(full_text)

            st.sidebar.success("Materiaali ja indeksi päivitetty onnistuneesti!")
            st.rerun()
        else:
            st.sidebar.warning("Valitse ensin tiedosto.")

    st.sidebar.markdown("### 📚 Käytössä olevat materiaalit")

    if has_materials():
        info = get_material_truncation_info()
        if info:
            st.sidebar.warning(
                f"⚠️✂️ Jotakin materiaalia on katkaistu: alkuperäinen pituus "
                f"{info['original_length']:,} merkkiä, käytössä {info['used_length']:,} merkkiä."
            )

        entries = list_material_entries()
        if entries:
            for entry in entries:
                name = entry["name"]
                enabled = entry.get("enabled", True)
                truncated = entry.get("truncated", False)

                col1, col2, col3 = st.sidebar.columns([0.6, 0.25, 0.15])

                # Nimi (+ ✂️ jos truncate)
                with col1:
                    label = f"**{name}**"
                    if truncated:
                        label += " ✂️"
                    st.markdown(label)

                # Käytössä-checkbox
                with col2:
                    new_enabled = st.checkbox(
                        "Käytössä",
                        value=enabled,
                        key=f"enabled_{entry['id']}",
                    )
                    if new_enabled != enabled:
                        set_file_enabled(name, new_enabled)
                        full_text = get_material_text()
                        build_index_from_material(full_text)
                        st.rerun()

                # Roskis
                with col3:
                    if st.button("🗑", key=f"del_{entry['id']}"):
                        remove_file_from_material_store(name)
                        full_text = get_material_text()
                        build_index_from_material(full_text)
                        st.sidebar.success("Materiaali poistettu.")
                        st.rerun()
        else:
            st.sidebar.write("_Ei vielä materiaalia._")
    else:
        st.sidebar.write("_Ei vielä materiaalia._")



def show_leaderboard():
    st.markdown("#### Palkintotaulu (top 5)")
    scores = get_top_scores(5)
    if not scores:
        st.write("Ei vielä tuloksia.")
        return

    for entry in scores:
        st.write(f"**{entry['name']}** – {entry['score']} pistettä ({entry['timestamp']})")


def start_new_game(mode: str, topic_hint: str = ""):
    st.session_state.game = {
        "active": True,
        "score": 0,
        "current_question": None,
        "hint_used": False,
        "skip_used": False,
        "mode": mode,
        "topic_hint": topic_hint,
    }


def game_ui():
    game = st.session_state.game
    user_name = st.session_state.user_name

    # Jos peli ei ole käynnissä, näytetään esittely vasemmalla ja palkintotaulu oikealla
    if not game["active"]:
        left_col, right_col = st.columns([2, 1])

        with left_col:
            st.subheader("🎮 Kysymyspeli kurssimateriaalista")

            st.markdown("""
            Tervetuloa kurssimateriaalin pohjalta toimivaan harjoittelupeliin! 🎯  

            Tässä pelissä saat monivalintakysymyksiä, jotka perustuvat suoraan lataamaasi kurssimateriaaliin. 
            
            Jokainen oikea vastaus tuo sinulle yhden pisteen.

            ❗ Jos vastaat väärin, peli päättyy – mutta voit aina aloittaa uuden pelin.
            """)

            st.markdown("#### Valitse kysymysten tyyli")

            mode_label = st.radio(
                "Kysymystyyppi",
                ["Satunnainen", "Räätälöity"],
                horizontal=True,
                label_visibility="collapsed",
                key="game_mode_radio",
            )

            topic_hint = ""
            internal_mode = "random"

            if mode_label == "Räätälöity":
                internal_mode = "tailored"
                topic_hint = st.text_input(
                    "Mistä materiaalisi aiheesta haluat kysymyksiä?",
                    placeholder="",
                    key="game_topic_hint",
                )
                st.caption(
                    "Voit kirjoittaa aiheen omin sanoin. "
                    "Yritän etsiä sitä vastaavat kohdat materiaalista."
                )
                st.caption("Valittuasi aiheen, paina ENTER ja sitten Aloita peli-painiketta.")
                
            else:
                internal_mode = "random"
                st.caption(
                    "Satunnainen: kysymykset tulevat sattumanvaraisesti eri kohdista materiaalia."
                )

            st.markdown(
                "❗ Kysymykset generoidaan ladatun kurssimateriaalin perusteella. "
                "Varmista, että olet lisännyt materiaalin sivupalkista."
            )

            if st.button("Aloita peli", type="primary"):
                topic_hint = topic_hint.strip()

                if internal_mode == "tailored":
                    if not topic_hint:
                        st.warning("Kirjoita jokin aihe räätälöityjä kysymyksiä varten.")
                        st.stop()

                    # Tarkistetaan, löytyykö aihe materiaalista YHTÄÄN
                    full_material = get_material_text().lower()
                    if topic_hint.lower() not in full_material:
                        st.error(
                            "En löytänyt kurssimateriaalista kohtia aiheesta, jonka annoit.\n\n"
                            "Kokeile täsmentää aihetta tai valitse toinen aihe."
                        )
                        st.stop()

                start_new_game(internal_mode, topic_hint)
                st.rerun()

        with right_col:
            show_leaderboard()

        return

    # Pelin asetukset
    mode = game.get("mode", "random")
    topic_hint = game.get("topic_hint", "")

    # Jos ei ole vielä kysymystä, luodaan
    if game["current_question"] is None:
        with st.spinner("Luodaan kysymys materiaalista..."):
            q = generate_question_from_material(
                user_name,
                mode=mode,
                topic_hint=topic_hint,
            )
        game["current_question"] = q

    q = game["current_question"]


    # Jos räätälöidyssä moodissa aihetta ei löytynyt ollenkaan
    if q.get("not_found"):
        st.error(
            "En löytänyt kurssimateriaalista kohtia aiheesta, jonka annoit.\n\n"
            "Kokeile täsmentää aihetta tai valitse toinen aihe ja aloita peli uudestaan."
        )
        if st.button("Lopeta peli"):
            game["active"] = False
            game["current_question"] = None
            st.rerun()

        # Näytetään silti palkintotaulu oikealla
        _, lb_col = st.columns([2, 1])
        with lb_col:
            show_leaderboard()
        return

    # vaihtoehdot
    option_labels = ["A", "B", "C", "D"]
    options = q["options"]
    if not options:
        st.error(
            "Kysymysten generointi epäonnistui. "
            "Koita lisätä materiaalia tai aloita peli uudestaan."
        )
        if st.button("Lopeta peli"):
            game["active"] = False
        _, lb_col = st.columns([2, 1])
        with lb_col:
            show_leaderboard()
        return

    # Tässä vaiheessa meillä pitäisi olla normaali kysymys + vaihtoehdot
    st.markdown(f"**Kysymys:** {q['question']}")

    choice = st.radio(
        "Valitse vastaus:",
        [f"{label}) {opt}" for label, opt in zip(option_labels, options)],
    )

    st.markdown(f"**Pisteet:** {game['score']}")

    # Rivillä: vasemmalla vastaus + palaute, keskellä vihje/ohitus, oikealla palkintotaulu
    answer_col, hint_col, skip_col, lb_col = st.columns([1.4, 1, 1, 1.6])

    # Palkintotaulu oikealla
    with lb_col:
        show_leaderboard()

    # Vastaa-nappi ja palaute
    with answer_col:
        if st.button("Vastaa"):
            if choice:
                chosen_index = [
                    f"{label}) {opt}" for label, opt in zip(option_labels, options)
                ].index(choice)

                if chosen_index == q["correct_index"]:
                    st.success("Oikein! 🎉")
                    st.info(q["explanation"])
                    game["score"] += 1
                    # Uusi kysymys
                    with st.spinner("Luodaan uusi kysymys..."):
                        q2 = generate_question_from_material(
                            user_name,
                            mode=mode,
                            topic_hint=topic_hint,
                        )
                    game["current_question"] = q2
                    st.rerun()
                else:
                    st.error("Väärin. 😢 Peli päättyy.")
                    start_new = st.button("Aloita uusi peli", type="primary")
                    st.info(
                        f"Oikea vastaus oli {option_labels[q['correct_index']]}) "
                        f"{options[q['correct_index']]}"
                    )
                    st.info(q["explanation"])
                    # tallennetaan tulos
                    add_score(user_name, game["score"])
                    game["active"] = False

                    if start_new:
                        # nollataan pelitila, mutta säilytetään valittu moodi ja aihe
                        game["score"] = 0
                        game["hint_used"] = False
                        game["skip_used"] = False

                        with st.spinner("Luodaan uusi kysymys..."):
                            q2 = generate_question_from_material(
                                user_name,
                                mode=mode,
                                topic_hint=topic_hint,
                            )

                        game["current_question"] = q2
                        game["active"] = True
                        st.rerun()

    # Vihje-nappi
    with hint_col:
        if st.button("Vihje", disabled=game["hint_used"]):
            with st.spinner("Haetaan vihje..."):
                hint = generate_hint(user_name, q["question"], q["options"])
            st.info(f"Vihje: {hint}")
            game["hint_used"] = True

    # Ohita kysymys
    with skip_col:
        if st.button("Ohita kysymys", disabled=game["skip_used"]):
            with st.spinner("Luodaan uusi kysymys..."):
                q2 = generate_question_from_material(
                    user_name,
                    mode=mode,
                    topic_hint=topic_hint,
                )
            game["current_question"] = q2
            game["skip_used"] = True
            st.rerun()


def chat_ui():
    user_name = st.session_state.user_name

    left_col, right_col = st.columns([2, 1])

    with left_col:
        st.subheader("💬 Keskustelu Thaalian kanssa")

        if not st.session_state.messages:
            st.info(
                f"Hei {user_name}! Olen tenttiin harjoitteluapuri Thaalia.\n\n"
                "Voit tehdä minun avullani seuraavia asioita:\n\n"
                "• **Keskustele** – kysy minulta mitä vain kurssimateriaalista\n\n"
                "• **Tiivistä tekstiä** – tee tiivistelmiä kurssimateriaalista\n\n"
                "• **Peli** – vastaa kysymyksiin kurssimateriaalista ja kerää pisteitä\n\n"
                "📌 Ennen kuin aloitat, lataa kurssimateriaalit **sivupalkista** kohdasta "
                "**Lataa kurssimateriaalia** ja paina **Lisää materiaali**.\n\n"
                "Kun olet lisännyt materiaalin, voit valita toiminnon sivupalkin valinnasta."
            )

        for msg in st.session_state.messages:
            if msg["role"] == "assistant":
                st.markdown(f"**Thaalia:** {msg['content']}")
            else:
                st.markdown(f"**{user_name}:** {msg['content']}")

    with right_col:
        st.subheader("Ohjeet")
        if not has_materials():
            st.warning(
                "Et ole vielä lisännyt kurssimateriaalia.\n\n"
                "➜ Avaa **vasemman yläkulman sivupalkki** (»), "
                "lataa kurssimateriaalit ja paina **Lisää materiaali**."
            )
        else:
            st.info(
                "Voit kysyä mitä vain kurssimateriaalista alareunan kentässä.\n\n"
                "Kokeile esim:\n"
                "• 'Selitä lyhyesti aiheesta X'\n"
            )

    user_input = st.chat_input("Kirjoita kysymys kurssimateriaalista:")

    if user_input is None:
        return

    if not user_input.strip():
        st.warning("Kirjoita jokin kysymys ennen lähettämistä.")
        return

    if not has_materials():
        st.session_state.messages.append(
            {
                "role": "user",
                "content": user_input.strip(),
            }
        )
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": (
                    "En löytänyt kurssimateriaalia, johon vastauksen voisi perustaa.\n\n"
                    "Lisää ensin kurssimateriaalit **sivupalkista**:\n"
                    "1. Avaa sivupalkki (» vasemmassa yläkulmassa),\n"
                    "2. Lataa PDF-, DOCX- tai tekstitiedosto,\n"
                    "3. Paina `Lisää materiaali`.\n\n"
                    "Sen jälkeen voimme jatkaa keskustelua, pelata peliä tai tehdä tiivistelmiä!"
                ),
            }
        )
        st.rerun()
        return

    st.session_state.messages.append(
        {"role": "user", "content": user_input.strip()}
    )

    with st.spinner("Thaalia miettii..."):
        answer, found, _ = chat_with_thaalia(
            user_name, user_input.strip(), st.session_state.messages
        )

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
        }
    )
    st.rerun()

def summarize_ui():
    user_name = st.session_state.user_name

    if not has_materials():
        st.subheader("Ohjeet")
        with st.container():
            st.warning(
                "Et ole vielä lisännyt kurssimateriaalia.\n\n"
                "➜ Avaa **vasemman yläkulman sivupalkki** (»), "
                "lataa kurssimateriaalit ja paina **Lisää materiaali**."
            )
        return

    if "last_summary" not in st.session_state:
        st.session_state.last_summary = ""
    if "last_topic" not in st.session_state:
        st.session_state.last_topic = ""
    if "last_context" not in st.session_state:
        st.session_state.last_context = ""
    if "last_found" not in st.session_state:
        st.session_state.last_found = False

    left_col, right_col = st.columns([2, 1])

    with left_col:
        st.subheader("📚 Tiivistä kurssimateriaalia")
        st.write(
            "Kirjoita aihe, josta haluat tiivistelmän "
            "(esim. 'tiivistä materiaaliani kolmeksi virkkeeksi'). "
            "Tiivistelmä perustuu kurssimateriaaliin, jos sieltä löytyy aiheeseen "
            "liittyvää tietoa."
        )

    with right_col:
        query = st.text_area("Mikä aihe tiivistetään?", key="summary_query")
        tiivista_clicked = st.button("Tiivistä", type="primary")
        tallenna_clicked = st.button("💾 Tallenna muistiinpanona")

    if tiivista_clicked:
        if query.strip():
            with st.spinner("Luodaan tiivistelmää..."):
                summary, found, context = summarize_from_material(
                    user_name, query.strip()
                )
            st.session_state.last_topic = query.strip()
            st.session_state.last_summary = summary
            st.session_state.last_context = context
            st.session_state.last_found = found

        else:
            st.warning("Kirjoita jokin aihe ennen tiivistystä.")

    if tallenna_clicked:
        with right_col:
            if st.session_state.last_summary:
                with st.spinner("Tallennetaan muistiinpano..."):
                    path = create_note_via_llm(
                        st.session_state.last_topic,
                        st.session_state.last_summary,
                    )
                st.success(f"Muistiinpano tallennettu tiedostoon:\n\n`{path}`")
            else:
                st.warning("Tee ensin tiivistelmä ennen muistiinpanon tallentamista.")

    with left_col:
        if st.session_state.last_summary:
            st.markdown("### Tiivistelmä")
            st.write(st.session_state.last_summary)

            if st.session_state.last_found and st.session_state.last_context.strip():
                with st.expander("Näytä katkelmat, joihin tiivistelmä perustuu"):
                    st.write(st.session_state.last_context)
            else:
                st.caption(
                    "Tämä tiivistelmä perustuu yleiseen tietoon, "
                    "joten kurssimateriaalin katkelmia ei näytetä."
                )
        else:
            st.info("Kirjoita aihe oikealle ja paina **Tiivistä**.")

def main():
    init_session_state()

    if not st.session_state.user_name:
        show_name_modal()
        return

    show_mode_selector()

    mode = st.session_state.mode
    if mode == "Keskustele":
        chat_ui()
    elif mode == "Tiivistä tekstiä":
        summarize_ui()
    elif mode == "Peli":
        game_ui()

if __name__ == "__main__":
    main()
