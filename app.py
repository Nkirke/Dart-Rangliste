from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="HGF Dart Rangliste", layout="centered")

# Klubfarver fra dine billeder: Dyb Blå (#001489) og Klar Rød (#F50A14)
HGF_BLAA = "#001489"
HGF_ROED = "#F50A14"

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Archivo+Black&display=swap');

    .hgf-header {{
        font-family: 'Archivo Black', Impact, sans-serif;
        font-size: 3.2rem;
        font-weight: 900;
        text-transform: uppercase;
        letter-spacing: -1.5px;
        line-height: 1.05;
        color: {HGF_BLAA};
        margin-bottom: 0.2rem;
        text-shadow: 3px 3px 0px {HGF_ROED};
    }}
    .hgf-sub {{
        font-size: 0.95rem;
        letter-spacing: 3px;
        text-transform: uppercase;
        color: {HGF_ROED};
        margin-bottom: 1.4rem;
        font-weight: 800;
    }}
    .stButton button {{
        min-height: 46px;
        font-weight: 600;
    }}
    </style>
    <div class="hgf-header">HGF DART RANGLISTE</div>
    <div class="hgf-sub">Klubmesterskab &amp; Udfordringer</div>
    """,
    unsafe_allow_html=True,
)

# Forbindelse til Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)


def indlaes_rangliste():
    df = conn.read(worksheet="Rangliste", ttl=0)
    kolonner = ["Spiller_ID", "Placering", "Navn"]
    if df is None or df.empty or "Spiller_ID" not in df.columns:
        return pd.DataFrame(columns=kolonner)

    df = df.dropna(subset=["Spiller_ID", "Navn"]).copy()
    if df.empty:
        return pd.DataFrame(columns=kolonner)

    df["Spiller_ID"] = pd.to_numeric(df["Spiller_ID"], errors="coerce")
    df["Placering"] = pd.to_numeric(df["Placering"], errors="coerce")
    df = df.dropna(subset=["Spiller_ID", "Placering"])

    df["Spiller_ID"] = df["Spiller_ID"].astype(int)
    df["Placering"] = df["Placering"].astype(int)
    df["Navn"] = df["Navn"].astype(str).str.strip()
    return df.sort_values("Placering").reset_index(drop=True)


def gem_rangliste(df):
    df = df.sort_values("Placering").reset_index(drop=True)
    if not df.empty:
        df["Placering"] = range(1, len(df) + 1)
    else:
        df = pd.DataFrame(columns=["Spiller_ID", "Placering", "Navn"])
    # Ryd arket først, så slettede rækker ikke efterlader "spøgelsesdata" i bunden
    conn.clear(worksheet="Rangliste")
    conn.update(worksheet="Rangliste", data=df)


def indlaes_kampe():
    df = conn.read(worksheet="Kampe", ttl=0)
    kolonner = [
        "Dato",
        "Udfordrer_ID",
        "Udfordrer_Navn",
        "Modstander_ID",
        "Modstander_Navn",
        "Vinder",
    ]
    if df is None or df.empty or "Dato" not in df.columns:
        return pd.DataFrame(columns=kolonner)

    df = df.dropna(subset=["Dato", "Udfordrer_ID", "Modstander_ID"]).copy()
    if df.empty:
        return pd.DataFrame(columns=kolonner)

    df["Udfordrer_ID"] = pd.to_numeric(df["Udfordrer_ID"], errors="coerce")
    df["Modstander_ID"] = pd.to_numeric(df["Modstander_ID"], errors="coerce")
    df = df.dropna(subset=["Udfordrer_ID", "Modstander_ID"])

    df["Udfordrer_ID"] = df["Udfordrer_ID"].astype(int)
    df["Modstander_ID"] = df["Modstander_ID"].astype(int)
    return df.reset_index(drop=True)


def gem_kamp(ny_kamp_dict):
    kampe_df = indlaes_kampe()
    ny_raekke = pd.DataFrame([ny_kamp_dict])
    kampe_df = pd.concat([kampe_df, ny_raekke], ignore_index=True)
    conn.clear(worksheet="Kampe")
    conn.update(worksheet="Kampe", data=kampe_df)


rangliste_df = indlaes_rangliste()
kampe_df = indlaes_kampe()

# --- SIDEMENU: TILFØJ / REDIGER / SLET SPILLERE ---
with st.sidebar:
    st.header("👤 Spiller-administration")

    # 1. Tilføj ny spiller
    st.subheader("Tilføj ny spiller")
    with st.form("ny_spiller_form", clear_on_submit=True):
        nyt_navn = st.text_input("Navn", placeholder="F.eks. Henrik Jensen")
        tilfoej_knap = st.form_submit_button("Tilføj til bunden ➕", use_container_width=True)

        if tilfoej_knap:
            rent_navn = nyt_navn.strip()
            if not rent_navn:
                st.warning("Skriv et navn først.")
            elif (
                not rangliste_df.empty
                and rent_navn.lower() in rangliste_df["Navn"].str.lower().values
            ):
                st.error("Der findes allerede en spiller med det navn.")
            else:
                nyt_id = (
                    1
                    if rangliste_df.empty
                    else int(rangliste_df["Spiller_ID"].max()) + 1
                )
                ny_placering = len(rangliste_df) + 1
                ny_raekke = pd.DataFrame(
                    [
                        {
                            "Spiller_ID": nyt_id,
                            "Placering": ny_placering,
                            "Navn": rent_navn,
                        }
                    ]
                )
                rangliste_df = pd.concat([rangliste_df, ny_raekke], ignore_index=True)
                gem_rangliste(rangliste_df)
                st.success(f"{rent_navn} er tilføjet som nr. {ny_placering}!")
                st.rerun()

    st.divider()

    # 2. Rediger eller slet spiller
    if not rangliste_df.empty:
        st.subheader("Ret eller slet spiller")
        spiller_valg_liste = [
            f"#{row['Placering']} - {row['Navn']} (ID:{row['Spiller_ID']})"
            for _, row in rangliste_df.iterrows()
        ]
        valgt_admin_tekst = st.selectbox("Vælg spiller", spiller_valg_liste)
        admin_id = int(valgt_admin_tekst.split("(ID:")[1].replace(")", ""))
        nuvaerende_navn = rangliste_df.loc[
            rangliste_df["Spiller_ID"] == admin_id, "Navn"
        ].values[0]

        with st.form("ret_spiller_form"):
            rettet_navn = st.text_input("Nyt navn", value=nuvaerende_navn)
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                gem_navn_knap = st.form_submit_button("Gem 💾", use_container_width=True)
            with col_s2:
                slet_spiller_knap = st.form_submit_button(
                    "Slet 🗑️", use_container_width=True
                )

            if gem_navn_knap:
                rent_rettet = rettet_navn.strip()
                if not rent_rettet:
                    st.warning("Navnet må ikke være tomt.")
                else:
                    rangliste_df.loc[
                        rangliste_df["Spiller_ID"] == admin_id, "Navn"
                    ] = rent_rettet
                    gem_rangliste(rangliste_df)
                    st.toast("Navn opdateret! ✅")
                    st.rerun()

            if slet_spiller_knap:
                rangliste_df = rangliste_df[rangliste_df["Spiller_ID"] != admin_id]
                gem_rangliste(rangliste_df)
                st.toast("Spiller slettet og placeringer opdateret! 🗑️")
                st.rerun()

# --- HOVEDFANER ---
tab_rangliste, tab_udfordr, tab_historik = st.tabs(
    ["🏆 Rangliste", "⚔️ Udfordr & Registrer kamp", "📜 Kamp-historik"]
)

# --- FANE 1: SELVE RANGLISTEN ---
with tab_rangliste:
    st.subheader("Aktuel stilling")
    if rangliste_df.empty:
        st.info(
            "Ranglisten er tom lige nu. Åbn sidemenuen (pil øverst til venstre) for at tilføje de første spillere!"
        )
    else:
        visnings_df = rangliste_df[["Placering", "Navn"]].copy()

        def format_placering(p):
            if p == 1:
                return "🥇 1"
            elif p == 2:
                return "🥈 2"
            elif p == 3:
                return "🥉 3"
            return f"#{p}"

        visnings_df["Placering"] = visnings_df["Placering"].apply(format_placering)
        st.dataframe(visnings_df, use_container_width=True, hide_index=True)

# --- FANE 2: UDFORDR & REGISTRER KAMP ---
with tab_udfordr:
    st.subheader("Start en udfordring")

    if len(rangliste_df) < 2:
        st.info("Der skal mindst være 2 spillere på ranglisten, før man kan udfordre.")
    else:
        spiller_navne = rangliste_df["Navn"].tolist()
        valgt_udfordrer_navn = st.selectbox(
            "1. Vælg dit eget navn (Udfordrer)", spiller_navne
        )

        udfordrer_row = rangliste_df[
            rangliste_df["Navn"] == valgt_udfordrer_navn
        ].iloc[0]
        udfordrer_id = int(udfordrer_row["Spiller_ID"])
        udfordrer_placering = int(udfordrer_row["Placering"])

        st.caption(f"Du ligger lige nu nummer **#{udfordrer_placering}** på ranglisten.")

        if udfordrer_placering == 1:
            st.success(
                "👑 Du ligger nummer 1! Du kan ikke udfordre nogen over dig – du skal bare forsvare tronen."
            )
        else:
            mulige_placeringer = [
                p for p in [udfordrer_placering - 1, udfordrer_placering - 2] if p >= 1
            ]
            mulige_modstandere = rangliste_df[
                rangliste_df["Placering"].isin(mulige_placeringer)
            ].sort_values("Placering", ascending=False)

            modstander_options = {
                f"#{row['Placering']} - {row['Navn']}": row
                for _, row in mulige_modstandere.iterrows()
            }

            valgt_modstander_label = st.selectbox(
                "2. Hvem vil du udfordre? (Kun 1 eller 2 pladser over dig)",
                list(modstander_options.keys()),
            )
            modstander_row = modstander_options[valgt_modstander_label]
            modstander_id = int(modstander_row["Spiller_ID"])
            modstander_navn = modstander_row["Navn"]
            modstander_placering = int(modstander_row["Placering"])

            # Tjek 6-dages cooldown mod præcis denne modstander
            cooldown_aktiv = False
            naeste_mulige_dato = None

            if not kampe_df.empty:
                tidligere_kampe = kampe_df[
                    (kampe_df["Udfordrer_ID"] == udfordrer_id)
                    & (kampe_df["Modstander_ID"] == modstander_id)
                ]
                if not tidligere_kampe.empty:
                    datoer = pd.to_datetime(
                        tidligere_kampe["Dato"], format="%Y-%m-%d", errors="coerce"
                    ).dropna()
                    if not datoer.empty:
                        seneste_kamp = datoer.max()
                        dage_siden = (datetime.now() - seneste_kamp).days
                        if dage_siden < 6:
                            cooldown_aktiv = True
                            naeste_mulige_dato = (
                                seneste_kamp + timedelta(days=6)
                            ).strftime("%d-%m-%Y")

            st.divider()

            if cooldown_aktiv:
                st.error(
                    f"⏳ **Cooldown aktiv:** Du har allerede udfordret **{modstander_navn}** for nylig. "
                    f"Du kan udfordre vedkommende igen fra d. **{naeste_mulige_dato}**."
                )
            else:
                st.write(
                    f"**Kamp:** {valgt_udfordrer_navn} (#{udfordrer_placering}) vs. {modstander_navn} (#{modstander_placering})"
                )
                vinder_valg = st.radio(
                    "3. Hvem vandt kampen?",
                    [
                        f"🏆 {valgt_udfordrer_navn} vandt (vi bytter plads!)",
                        f"🛡️ {modstander_navn} vandt (ingen ændring på listen)",
                    ],
                )

                if st.button("Registrer kampresultat ✅", use_container_width=True):
                    i_dag = datetime.now().strftime("%Y-%m-%d")
                    udfordrer_vandt = vinder_valg.startswith("🏆")
                    vinder_navn = (
                        valgt_udfordrer_navn if udfordrer_vandt else modstander_navn
                    )

                    gem_kamp(
                        {
                            "Dato": i_dag,
                            "Udfordrer_ID": udfordrer_id,
                            "Udfordrer_Navn": valgt_udfordrer_navn,
                            "Modstander_ID": modstander_id,
                            "Modstander_Navn": modstander_navn,
                            "Vinder": vinder_navn,
                        }
                    )

                    if udfordrer_vandt:
                        idx_udf = rangliste_df.index[
                            rangliste_df["Spiller_ID"] == udfordrer_id
                        ][0]
                        idx_mod = rangliste_df.index[
                            rangliste_df["Spiller_ID"] == modstander_id
                        ][0]

                        rangliste_df.at[idx_udf, "Placering"] = modstander_placering
                        rangliste_df.at[idx_mod, "Placering"] = udfordrer_placering
                        gem_rangliste(rangliste_df)

                        st.success(
                            f"Tillykke {valgt_udfordrer_navn}! Du overtager #{modstander_placering}, og {modstander_navn} rykker ned på #{udfordrer_placering}."
                        )
                    else:
                        st.info(
                            f"{modstander_navn} forsvarede sin plads! Placeringerne forbliver uændrede."
                        )

                    st.rerun()

# --- FANE 3: KAMP-HISTORIK ---
with tab_historik:
    st.subheader("Seneste udfordringer")
    if kampe_df.empty:
        st.info("Ingen kampe er registreret endnu.")
    else:
        vis_kampe = kampe_df[
            ["Dato", "Udfordrer_Navn", "Modstander_Navn", "Vinder"]
        ].copy()
        vis_kampe.columns = ["Dato", "Udfordrer", "Udfordret", "Vinder"]
        vis_kampe = vis_kampe.iloc[::-1]
        st.dataframe(vis_kampe, use_container_width=True, hide_index=True)