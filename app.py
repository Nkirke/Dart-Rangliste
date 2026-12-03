from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="HGF Dart Rangliste", layout="wide")

# Klubfarver: Dyb Blå (#001489) og Klar Rød (#F50A14)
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
    """,
    unsafe_allow_html=True,
)

conn = st.connection("gsheets", type=GSheetsConnection)


def format_dk_tal(val):
    if val is None or pd.isna(val) or float(val) <= 0:
        return "-"
    return f"{float(val):.2f}".replace(".", ",")


def indlaes_rangliste():
    kolonner = ["Spiller_ID", "Placering", "Navn"]
    try:
        df = conn.read(worksheet="Rangliste", ttl=60)
    except Exception as e:
        st.error(f"Kunne ikke læse arket 'Rangliste': {e}")
        return pd.DataFrame(columns=kolonner)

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
    conn.clear(worksheet="Rangliste")
    conn.update(worksheet="Rangliste", data=df)
    st.cache_data.clear()


def indlaes_kampe():
    kolonner = [
        "Dato",
        "Udfordrer_ID",
        "Udfordrer_Navn",
        "Modstander_ID",
        "Modstander_Navn",
        "Vinder",
        "Kamp_ID",
    ]
    try:
        df = conn.read(worksheet="Kampe", ttl=60)
    except Exception as e:
        st.warning(f"Kunne ikke læse arket 'Kampe' ({e}). Tjek at fanen hedder 'Kampe'.")
        return pd.DataFrame(columns=kolonner)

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

    if "Kamp_ID" not in df.columns:
        df["Kamp_ID"] = range(1, len(df) + 1)
    else:
        df["Kamp_ID"] = pd.to_numeric(df["Kamp_ID"], errors="coerce")
        manglende = df["Kamp_ID"].isna()
        if manglende.any():
            start_id = int(df["Kamp_ID"].max()) + 1 if not df["Kamp_ID"].dropna().empty else 1
            df.loc[manglende, "Kamp_ID"] = range(start_id, start_id + int(manglende.sum()))
        df["Kamp_ID"] = df["Kamp_ID"].astype(int)

    return df.reset_index(drop=True)


def gem_kamp(ny_kamp_dict, nuvaerende_kampe_df):
    ny_raekke = pd.DataFrame([ny_kamp_dict])
    opdateret_df = pd.concat([nuvaerende_kampe_df, ny_raekke], ignore_index=True)
    conn.clear(worksheet="Kampe")
    conn.update(worksheet="Kampe", data=opdateret_df)
    st.cache_data.clear()


def indlaes_statistik():
    kolonner = ["Dato", "Spiller_ID", "Navn", "Avg", "Luk", "Bedste_Leg", "Kamp_ID"]
    try:
        df = conn.read(worksheet="Statistik", ttl=60)
    except Exception as e:
        st.warning(f"Kunne ikke læse arket 'Statistik' ({e}). Tjek at fanen hedder 'Statistik'.")
        return pd.DataFrame(columns=kolonner)

    if df is None or df.empty or "Spiller_ID" not in df.columns:
        return pd.DataFrame(columns=kolonner)

    df = df.dropna(subset=["Spiller_ID"]).copy()
    if df.empty:
        return pd.DataFrame(columns=kolonner)

    df["Spiller_ID"] = pd.to_numeric(df["Spiller_ID"], errors="coerce")
    df["Avg"] = pd.to_numeric(df["Avg"], errors="coerce").fillna(0.0)
    df["Luk"] = pd.to_numeric(df["Luk"], errors="coerce").fillna(0)
    df["Bedste_Leg"] = pd.to_numeric(df["Bedste_Leg"], errors="coerce").fillna(0)

    if "Kamp_ID" in df.columns:
        df["Kamp_ID"] = pd.to_numeric(df["Kamp_ID"], errors="coerce")
    else:
        df["Kamp_ID"] = pd.NA

    df = df.dropna(subset=["Spiller_ID"])
    df["Spiller_ID"] = df["Spiller_ID"].astype(int)
    df["Luk"] = df["Luk"].astype(int)
    df["Bedste_Leg"] = df["Bedste_Leg"].astype(int)
    return df.reset_index(drop=True)


def gem_statistik(nye_raekker_liste, nuvaerende_stat_df):
    nye_df = pd.DataFrame(nye_raekker_liste)
    opdateret_df = pd.concat([nuvaerende_stat_df, nye_df], ignore_index=True)
    conn.clear(worksheet="Statistik")
    conn.update(worksheet="Statistik", data=opdateret_df)
    st.cache_data.clear()


def parse_tal(tekst, er_decimaltal=False):
    rent = str(tekst).strip().replace(",", ".")
    if not rent:
        return 0.0 if er_decimaltal else 0
    try:
        val = float(rent)
        if val < 0:
            return None
        return round(val, 2) if er_decimaltal else int(round(val))
    except ValueError:
        return None


rangliste_df = indlaes_rangliste()
kampe_df = indlaes_kampe()
stat_df = indlaes_statistik()

# --- SIDEMENU: TILFØJ / REDIGER / SLET SPILLERE ---
with st.sidebar:
    st.header("👤 Spiller-administration")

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

    st.divider()
    if st.button("🔄 Opdater data fra ark", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# --- HOVEDFANER ---
tab_rangliste, tab_udfordr, tab_historik = st.tabs(
    ["🏆 Rangliste", "⚔️ Udfordr & Registrer kamp", "📜 Kamp-historik"]
)

# --- FANE 1: SELVE RANGLISTEN MED STATISTIK ---
with tab_rangliste:
    st.subheader("Aktuel stilling & statistik")
    if rangliste_df.empty:
        st.info(
            "Ranglisten er tom lige nu. Åbn sidemenuen (pil øverst til venstre) for at tilføje de første spillere!"
        )
    else:
        def format_placering(p):
            if p == 1:
                return "🥇 1"
            elif p == 2:
                return "🥈 2"
            elif p == 3:
                return "🥉 3"
            return f"#{p}"

        raekker = []
        for _, row in rangliste_df.iterrows():
            s_id = int(row["Spiller_ID"])
            spiller_stats = (
                stat_df[stat_df["Spiller_ID"] == s_id]
                if not stat_df.empty
                else pd.DataFrame()
            )

            if not spiller_stats.empty:
                gyldige_avg = spiller_stats[spiller_stats["Avg"] > 0]["Avg"]
                if not gyldige_avg.empty:
                    sidste_10_avg = format_dk_tal(gyldige_avg.tail(10).mean())
                    bedste_avg = format_dk_tal(gyldige_avg.max())
                else:
                    sidste_10_avg = "-"
                    bedste_avg = "-"

                gyldige_luk = spiller_stats[spiller_stats["Luk"] > 0]["Luk"]
                hoejeste_luk = f"{int(gyldige_luk.max())}" if not gyldige_luk.empty else "-"

                gyldige_legs = spiller_stats[spiller_stats["Bedste_Leg"] > 0][
                    "Bedste_Leg"
                ]
                bedste_leg = (
                    f"{int(gyldige_legs.min())} pile"
                    if not gyldige_legs.empty
                    else "-"
                )
            else:
                sidste_10_avg = "-"
                bedste_avg = "-"
                hoejeste_luk = "-"
                bedste_leg = "-"

            raekker.append(
                {
                    "Placering": format_placering(int(row["Placering"])),
                    "Navn": row["Navn"],
                    "Average": sidste_10_avg,
                    "Bedste Average": bedste_avg,
                    "Højeste Luk": hoejeste_luk,
                    "Bedste Leg": bedste_leg,
                }
            )

        visnings_df = pd.DataFrame(raekker)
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
                with st.form("registrer_kamp_form"):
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

                    st.divider()
                    st.write("**4. Kampstatistik (valgfrit – lad felterne stå tomme hvis ikke relevant)**")

                    col_stat1, col_stat2 = st.columns(2)
                    with col_stat1:
                        st.markdown(f"**{valgt_udfordrer_navn}**")
                        udf_avg_str = st.text_input(
                            "Kamp Average", placeholder="F.eks. 54,2"
                        )
                        udf_luk_str = st.text_input(
                            "Højeste Luk", placeholder="F.eks. 112"
                        )
                        udf_leg_str = st.text_input(
                            "Bedste Leg (antal pile)", placeholder="F.eks. 18"
                        )

                    with col_stat2:
                        st.markdown(f"**{modstander_navn}**")
                        mod_avg_str = st.text_input(
                            "Kamp Average", placeholder="F.eks. 51,8"
                        )
                        mod_luk_str = st.text_input(
                            "Højeste Luk", placeholder="F.eks. 96"
                        )
                        mod_leg_str = st.text_input(
                            "Bedste Leg (antal pile)", placeholder="F.eks. 21"
                        )

                    gem_kamp_knap = st.form_submit_button(
                        "Registrer kampresultat ✅", use_container_width=True
                    )

                    if gem_kamp_knap:
                        udf_avg = parse_tal(udf_avg_str, er_decimaltal=True)
                        udf_luk = parse_tal(udf_luk_str, er_decimaltal=False)
                        udf_leg = parse_tal(udf_leg_str, er_decimaltal=False)
                        mod_avg = parse_tal(mod_avg_str, er_decimaltal=True)
                        mod_luk = parse_tal(mod_luk_str, er_decimaltal=False)
                        mod_leg = parse_tal(mod_leg_str, er_decimaltal=False)

                        if None in [udf_avg, udf_luk, udf_leg, mod_avg, mod_luk, mod_leg]:
                            st.error("Tjek at der kun er indtastet gyldige tal i statistikfelterne.")
                        elif udf_avg > 180 or mod_avg > 180:
                            st.error("Kamp Average kan ikke være over 180.")
                        elif udf_luk > 170 or mod_luk > 170:
                            st.error("Højeste luk kan ikke være over 170.")
                        else:
                            i_dag = datetime.now().strftime("%Y-%m-%d")
                            udfordrer_vandt = vinder_valg.startswith("🏆")
                            vinder_navn = (
                                valgt_udfordrer_navn if udfordrer_vandt else modstander_navn
                            )
                            ny_kamp_id = (
                                1
                                if kampe_df.empty
                                else int(kampe_df["Kamp_ID"].max()) + 1
                            )

                            gem_kamp(
                                {
                                    "Dato": i_dag,
                                    "Udfordrer_ID": udfordrer_id,
                                    "Udfordrer_Navn": valgt_udfordrer_navn,
                                    "Modstander_ID": modstander_id,
                                    "Modstander_Navn": modstander_navn,
                                    "Vinder": vinder_navn,
                                    "Kamp_ID": ny_kamp_id,
                                },
                                kampe_df,
                            )

                            nye_stats = []
                            if udf_avg > 0 or udf_luk > 0 or udf_leg > 0:
                                nye_stats.append(
                                    {
                                        "Dato": i_dag,
                                        "Spiller_ID": udfordrer_id,
                                        "Navn": valgt_udfordrer_navn,
                                        "Avg": udf_avg,
                                        "Luk": int(udf_luk),
                                        "Bedste_Leg": int(udf_leg),
                                        "Kamp_ID": ny_kamp_id,
                                    }
                                )
                            if mod_avg > 0 or mod_luk > 0 or mod_leg > 0:
                                nye_stats.append(
                                    {
                                        "Dato": i_dag,
                                        "Spiller_ID": modstander_id,
                                        "Navn": modstander_navn,
                                        "Avg": mod_avg,
                                        "Luk": int(mod_luk),
                                        "Bedste_Leg": int(mod_leg),
                                        "Kamp_ID": ny_kamp_id,
                                    }
                                )
                            if nye_stats:
                                gem_statistik(nye_stats, stat_df)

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
        omvendt_df = kampe_df.iloc[::-1].reset_index(drop=True)
        vis_kampe = omvendt_df[
            ["Dato", "Udfordrer_Navn", "Modstander_Navn", "Vinder"]
        ].copy()
        vis_kampe.columns = ["Dato", "Udfordrer", "Udfordret", "Vinder"]

        col_venstre, col_hoejre = st.columns([1.35, 1])

        with col_venstre:
            st.caption("Klik på en række for at se kampens statistik til højre:")
            event = st.dataframe(
                vis_kampe,
                use_container_width=True,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
            )

        with col_hoejre:
            valgte_raekker = event.selection.rows if event and event.selection else []
            if valgte_raekker:
                valgt_kamp = omvendt_df.iloc[valgte_raekker[0]]
                kamp_id = int(valgt_kamp["Kamp_ID"])
                kamp_dato = str(valgt_kamp["Dato"])
                spiller_a = str(valgt_kamp["Udfordrer_Navn"])
                spiller_a_id = int(valgt_kamp["Udfordrer_ID"])
                spiller_b = str(valgt_kamp["Modstander_Navn"])
                spiller_b_id = int(valgt_kamp["Modstander_ID"])

                st.markdown(f"**Kampdetaljer ({kamp_dato})**")

                kamp_stats = (
                    stat_df[stat_df["Kamp_ID"] == kamp_id]
                    if not stat_df.empty and "Kamp_ID" in stat_df.columns
                    else pd.DataFrame()
                )

                # Fallback hvis en kamp er fra før Kamp_ID blev gemt på statistik-rækker
                if kamp_stats.empty and not stat_df.empty:
                    kamp_stats = stat_df[
                        (stat_df["Dato"].astype(str) == kamp_dato)
                        & (stat_df["Spiller_ID"].isin([spiller_a_id, spiller_b_id]))
                    ]

                def hent_spiller_kamp_tal(s_id, s_navn):
                    if kamp_stats.empty:
                        return None
                    r = kamp_stats[kamp_stats["Spiller_ID"] == s_id]
                    if r.empty:
                        r = kamp_stats[kamp_stats["Navn"] == s_navn]
                    return r.iloc[-1] if not r.empty else None

                stat_a = hent_spiller_kamp_tal(spiller_a_id, spiller_a)
                stat_b = hent_spiller_kamp_tal(spiller_b_id, spiller_b)

                def fmt_avg(s):
                    return format_dk_tal(s["Avg"]) if s is not None else "-"

                def fmt_luk(s):
                    if s is None or int(s["Luk"]) <= 0:
                        return "-"
                    return str(int(s["Luk"]))

                def fmt_leg(s):
                    if s is None or int(s["Bedste_Leg"]) <= 0:
                        return "-"
                    return str(int(s["Bedste_Leg"]))

                detalje_tabel = pd.DataFrame(
                    [
                        {
                            "": "Kamp Average",
                            spiller_a: fmt_avg(stat_a),
                            spiller_b: fmt_avg(stat_b),
                        },
                        {
                            "": "Højeste Luk",
                            spiller_a: fmt_luk(stat_a),
                            spiller_b: fmt_luk(stat_b),
                        },
                        {
                            "": "Bedste Leg",
                            spiller_a: fmt_leg(stat_a),
                            spiller_b: fmt_leg(stat_b),
                        },
                    ]
                )

                st.dataframe(detalje_tabel, use_container_width=True, hide_index=True)
            else:
                st.info("Klik på en kamp i tabellen til venstre for at vise statistikken her.")