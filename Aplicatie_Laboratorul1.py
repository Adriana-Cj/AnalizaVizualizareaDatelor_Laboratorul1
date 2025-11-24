import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.dates as mdates
from datetime import datetime
from io import BytesIO
import seaborn as sns

st.set_page_config(page_title="Analiză Energie", layout="wide", page_icon="⚡")

# st.title("Analiza profundă a datelor energetice")
st.title("Sistemul energetic al României – Analiză completă 2024–2025")


# === ÎNCĂRCARE DATE CU CACHE ===
@st.cache_data
def load_data():
    df = pd.read_csv("data_clean2.csv")
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['luna'] = pd.to_numeric(df['luna'], errors='coerce').astype('Int64')
    df['an'] = pd.to_numeric(df['an'], errors='coerce').astype('Int64')
    df['zi_saptamanii'] = df['zi_saptamanii'].str.lower()
    return df


df = load_data()

# === DICT-uri pentru afișare ===
luni_dict = {1: "Ianuarie", 2: "Februarie", 3: "Martie", 4: "Aprilie", 5: "Mai", 6: "Iunie",
             7: "Iulie", 8: "August", 9: "Septembrie", 10: "Octombrie", 11: "Noiembrie", 12: "Decembrie"}
zile_dict = {"monday": "Luni", "tuesday": "Marți", "wednesday": "Miercuri", "thursday": "Joi",
             "friday": "Vineri", "saturday": "Sâmbătă", "sunday": "Duminică"}

# === SIDEBAR - FILTRARE AVANSATĂ CU LIMITĂRI DIN DATE ===
st.sidebar.header("Filtre Avansate")

# 1. Interval de date (limitat la min/max din date)
date_min = df['date'].min().date()
date_max = df['date'].max().date()
col1, col2 = st.sidebar.columns(2)
with col1:
    start_date = st.date_input("De la", date_min, min_value=date_min, max_value=date_max, key="start_date")
with col2:
    end_date = st.date_input("Până la", date_max, min_value=date_min, max_value=date_max, key="end_date")

# 2. Ani (doar cei existenți)
available_years = sorted(df['an'].dropna().unique().astype(int))
selected_years = st.sidebar.multiselect("Ani", available_years, default=available_years)

# 3. Luni
selected_months = st.sidebar.multiselect("Luni", options=list(luni_dict.keys()), format_func=lambda x: luni_dict[x])

# 4. Zile săptămână
selected_days = st.sidebar.multiselect("Zilele săptămânii", options=list(zile_dict.keys()),
                                       format_func=lambda x: zile_dict[x])

# 5. Tipuri energie
energy_types = ['carbune', 'hidro', 'hidrocarburi', 'nuclear', 'eolian', 'fotovolt', 'biomasa']
selected_energies = st.sidebar.multiselect("Tipuri de energie", energy_types, default=energy_types)

# 6. Interval orar
col_hour1, col_hour2 = st.sidebar.columns(2)
with col_hour1:
    start_hour = st.selectbox("De la ora", options=list(range(0, 24)), index=0)
with col_hour2:
    end_hour = st.selectbox("Până la ora", options=list(range(0, 24)), index=23)

# 7. Praguri producție/consum (cu limite din date) - MODIFICAT
st.sidebar.subheader("Praguri (opțional)")
max_prod = int(df['productie'].max()) if not df.empty else 100000
max_cons = int(df['consum'].max()) if not df.empty else 100000

prod_range = st.sidebar.slider(
    "Interval Producție (MWh)",
    min_value=0,
    max_value=max_prod,
    value=(0, max_prod),
    step=100
)

cons_range = st.sidebar.slider(
    "Interval Consum (MWh)",
    min_value=0,
    max_value=max_cons,
    value=(0, max_cons),
    step=100
)

# === APLICARE FILTRARE ===
df_filtered = df.copy()
df_filtered = df_filtered[
    (df_filtered['date'] >= pd.to_datetime(start_date)) & (df_filtered['date'] <= pd.to_datetime(end_date))]
if selected_years:
    df_filtered = df_filtered[df_filtered['an'].isin(selected_years)]
if selected_months:
    df_filtered = df_filtered[df_filtered['luna'].isin(selected_months)]
if selected_days:
    df_filtered = df_filtered[df_filtered['zi_saptamanii'].isin(selected_days)]
df_filtered = df_filtered[(df_filtered['ora'] >= start_hour) & (df_filtered['ora'] <= end_hour)]
df_filtered = df_filtered[(df_filtered['productie'] >= prod_range[0]) & (df_filtered['productie'] <= prod_range[1])]
df_filtered = df_filtered[(df_filtered['consum'] >= cons_range[0]) & (df_filtered['consum'] <= cons_range[1])]

filtered_count = len(df_filtered)
total_count = len(df)
st.sidebar.markdown("---")
st.sidebar.markdown(
    f"""<div style='padding: 10px; border: 2px solid #ff4b4b; border-radius: 5px; background-color: #ffe5e5;'>
    <p style='margin: 0; color: #333; font-size: 14px;'>
    Înregistrări filtrate: <strong>{filtered_count:,}</strong> din <strong>{total_count:,}</strong>
    </p>
    </div>""",
    unsafe_allow_html=True
)


# === FUNCȚIE PDF ===
def generate_pdf(fig):
    buf = BytesIO()
    fig.savefig(buf, format="pdf", bbox_inches='tight', dpi=200)
    buf.seek(0)
    return buf


# ====================================================================================================================
# ====================================================================================================================

# === TAB-URI ===
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Producție pe tipuri de energie",
    "Heatmaps Energie",
    "Analiză sold",
    "Pattern-uri zilnice și săptămânale",
    "Comparativ producție și consum"
])

# === TAB 1 ===
with tab1:
    st.header("Producție pe tipuri de energie")
    st.markdown("### Analiza comparativă a producției lunare pe surse energetice")
    if selected_energies and not df_filtered.empty:
        monthly_sum = df_filtered.groupby('luna')[selected_energies].sum().reindex(range(1, 13), fill_value=0)
        fig1, ax = plt.subplots(figsize=(12, 7))
        bottom = np.zeros(len(monthly_sum))
        palette = plt.get_cmap('Set2').colors[:len(selected_energies)]
        for i, energy in enumerate(selected_energies):
            values = monthly_sum[energy].values
            ax.bar(monthly_sum.index, values, width=0.7, bottom=bottom, color=palette[i], label=energy)
            for j, val in enumerate(values):
                if val > 0:
                    if energy == 'biomasa':
                        ax.text(monthly_sum.index[j], bottom[j] + val, f"{int(val):,}".replace(",", " "),
                                ha='center', va='bottom', fontsize=9)
                    else:
                        ax.text(monthly_sum.index[j], bottom[j] + val / 2, f"{int(val):,}".replace(",", " "),
                                ha='center', va='center', fontsize=9)
            bottom += values

        ax.set_title("Producția lunară pe tipuri de energie", fontsize=16)
        ax.set_xlabel("Luna", fontsize=12)
        ax.set_ylabel("Producție totală", fontsize=12)
        ax.legend(title="Tip energie", bbox_to_anchor=(1.05, 1), loc='upper left')
        y_max = (bottom.max() // 100000 + 1) * 100000
        y_ticks = np.arange(0, y_max + 1, 100000)
        ax.set_yticks(y_ticks)
        ax.set_yticklabels([f"{int(y):,}".replace(",", " ") for y in y_ticks])
        ax.yaxis.grid(True, linestyle='--', alpha=0.5)
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels([luni_dict[i] for i in range(1, 13)], rotation=45)
        plt.tight_layout()
        st.pyplot(fig1)

        col_d3, col_b3 = st.columns([4, 1])
        with col_d3:
            st.caption("Distribuția totală lunară a producției pe surse de energie.")
        with col_b3:
            st.download_button("Descarcă PDF", data=generate_pdf(fig1),
                               file_name="productie_lunara_tipuri.pdf", mime="application/pdf", key="dl_tab2")
    else:
        st.warning("Selectați cel puțin un tip de energie sau verificați filtrele.")

# === TAB 2 ===
with tab2:
    st.header("Heatmaps energie")
    st.markdown("### Profil orar al producției medii pe surse energetice")
    if selected_energies and not df_filtered.empty:
        pivot_ora = df_filtered.groupby('ora')[selected_energies].mean().T
        fig_ora, ax = plt.subplots(figsize=(16, 6))
        sns.heatmap(pivot_ora, cmap="YlGnBu", annot=True, annot_kws={"size": 8}, fmt=".0f", ax=ax,
                    cbar_kws={'label': 'MWh'})
        ax.set_title("Producție medie pe tipuri de energie vs Ora zilei", fontsize=14, pad=20)
        ax.set_xlabel("Ora din zi", fontsize=12)
        ax.set_ylabel("Tip energie", fontsize=12)
        plt.tight_layout()
        st.pyplot(fig_ora)

        col_d1, col_b1 = st.columns([4, 1])
        with col_d1:
            st.caption("Contribuția medie orară a fiecărui tip de energie selectat pe parcursul zilei.")
        with col_b1:
            st.download_button("Descarcă PDF", data=generate_pdf(fig_ora),
                               file_name="heatmap_energie_ora.pdf", mime="application/pdf", key="dl_hm_ora")
    else:
        st.warning("Selectați cel puțin un tip de energie în sidebar sau verificați filtrele.")

    st.markdown("---")

    st.markdown("### Variabilitatea sezonieră a producției pe surse energetice")
    if selected_energies and not df_filtered.empty:
        pivot_luna = df_filtered.groupby('luna')[selected_energies].mean()
        if pivot_luna.empty:
            st.warning("Nu există date pentru lunile selectate.")
        else:
            fig_luna, ax = plt.subplots(figsize=(max(8, len(pivot_luna.columns) * 2), 6))
            sns.heatmap(pivot_luna.T, cmap="YlOrRd", annot=True, annot_kws={"size": 9}, fmt=".0f", ax=ax,
                        cbar_kws={'label': 'MWh'})
            ax.set_title("Producție medie pe tipuri de energie vs Lună", fontsize=14, pad=20)
            ax.set_xlabel("Luna", fontsize=12)
            ax.set_ylabel("Tip energie", fontsize=12)
            luna_ticks = pivot_luna.index.astype(int)
            ax.set_xticklabels([luni_dict.get(l, str(l)) for l in luna_ticks], rotation=0)
            plt.tight_layout()
            st.pyplot(fig_luna)

            col_d2, col_b2 = st.columns([4, 1])
            with col_d2:
                st.caption(
                    "Producția medie lunară pentru fiecare sursă de energie, evidențiind sezonalitatea.")
            with col_b2:
                st.download_button("Descarcă PDF", data=generate_pdf(fig_luna),
                                   file_name="heatmap_energie_luna.pdf", mime="application/pdf", key="dl_hm_luna")
    else:
        st.warning("Selectați cel puțin un tip de energie în sidebar sau verificați filtrele.")

# === TAB 3 ===
with tab3:
    st.header("Analiză sold")
    st.markdown("### Analiza comparativă a soldului energetic zilnic (2024 vs 2025)")
    df_sold = df_filtered[df_filtered['an'].isin([2024, 2025])]
    if not df_sold.empty:
        sold_zilnic = df_sold.groupby(['date', 'an'])['sold'].mean().reset_index()
        years_present = sold_zilnic['an'].unique()
        n_plots = len(years_present)
        fig2, axes = plt.subplots(n_plots, 1, figsize=(18, 5 * n_plots))
        if n_plots == 1: axes = [axes]
        colors = {2024: '#1f77b4', 2025: '#ff7f0e'}
        for i, year in enumerate(years_present):
            data = sold_zilnic[sold_zilnic['an'] == year]
            axes[i].plot(data['date'], data['sold'], color=colors[year], linewidth=1.2)
            axes[i].xaxis.set_major_locator(mdates.MonthLocator())
            axes[i].xaxis.set_major_formatter(mdates.DateFormatter('%b'))
            axes[i].set_title(f"Soldul zilnic - {year}", fontsize=16)
            axes[i].set_ylabel("Sold", fontsize=12)
            axes[i].grid(True, linestyle='--', alpha=0.6)
            if i == len(years_present) - 1:
                axes[i].set_xlabel("Luna", fontsize=12)
        plt.tight_layout()
        st.pyplot(fig2)

        col_d4, col_b4 = st.columns([4, 1])
        with col_d4:
            st.caption("Evoluția zilnică a soldului energetic (producție - consum) pentru fiecare an disponibil.")
        with col_b4:
            st.download_button("Descarcă PDF", data=generate_pdf(fig2),
                               file_name="sold_zilnic.pdf", mime="application/pdf", key="dl_sold_zilnic")
    else:
        st.warning("Nu există date pentru sold zilnic în intervalul selectat.")

    st.markdown("---")

    st.markdown("### Evoluția temporală a soldului energetic lunar")
    sold_lunar = df_filtered.groupby(['an', 'luna'])['sold'].mean().reset_index()
    sold_lunar['data_luna'] = pd.to_datetime(
        sold_lunar['an'].astype(str) + "-" + sold_lunar['luna'].astype(str) + "-01")
    if not sold_lunar.empty:
        fig3, ax = plt.subplots(figsize=(14, 6))
        ax.plot(sold_lunar['data_luna'], sold_lunar['sold'], color='#1f77b4', linewidth=2,
                marker='o', markersize=7, markerfacecolor="#a6cfe6")
        ax.set_title("Seria temporară a soldului (lunar)", fontsize=16)
        ax.set_ylabel("Sold (MWh)", fontsize=12)
        ax.set_xlabel("Data", fontsize=12)
        ax.yaxis.grid(True, linestyle='--', alpha=0.6)
        ax.legend(["Sold lunar"])
        for _, row in sold_lunar.iterrows():
            ax.text(row['data_luna'], row['sold'] + sold_lunar['sold'].max() * 0.045,
                    f"{row['sold']:.0f}", ha='center', fontsize=10)
        plt.xticks(rotation=45)
        plt.tight_layout()
        st.pyplot(fig3)

        col_d5, col_b5 = st.columns([4, 1])
        with col_d5:
            st.caption("Tendința lunară a soldului energetic pe întreaga perioadă analizată.")
        with col_b5:
            st.download_button("Descarcă PDF", data=generate_pdf(fig3),
                               file_name="sold_lunar.pdf", mime="application/pdf", key="dl_sold_lunar")
    else:
        st.warning("Nu există date pentru sold lunar.")

# === TAB 4 ===
with tab4:
    st.header("Pattern-uri zilnice și săptămânale")
    st.markdown("### Identificarea vârfurilor de producție în profilul orar")
    peek_ora = df_filtered.groupby('ora')['productie'].mean().reset_index()
    if not peek_ora.empty:
        peak_value = peek_ora['productie'].max()
        peak_hour = peek_ora.loc[peek_ora['productie'].idxmax(), 'ora']
        mean_value = peek_ora['productie'].mean()
        fig4, ax = plt.subplots(figsize=(12, 6))
        ax.plot(peek_ora['ora'], peek_ora['productie'], linewidth=3, color="#6baed6",
                marker='o', markersize=8, markerfacecolor="#9ecae1")
        ax.axhline(mean_value, color='black', linestyle='--', label=f'Medie: {mean_value:.0f} MWh')
        ax.plot(peak_hour, peak_value, 'ro', markersize=10,
                label=f'Peak: ora {peak_hour}, {peak_value:.0f} MWh')
        ax.set_title("Peak-ul producției pe ore", fontsize=16)
        ax.set_xlabel("Ora zilei", fontsize=12)
        ax.set_ylabel("Producție medie", fontsize=12)
        ax.set_xticks(range(0, 24))
        ax.grid(True, linestyle='--', alpha=0.3)
        ax.legend()
        for i, val in enumerate(peek_ora['productie']):
            ax.text(peek_ora['ora'][i], val + peek_ora['productie'].max() * 0.005,
                    f"{val:.0f}", ha='center', fontsize=9)
        plt.tight_layout()
        st.pyplot(fig4)

        col_d6, col_b6 = st.columns([4, 1])
        with col_d6:
            st.caption("Profilul orar mediu al producției totale, cu evidențierea orei de vârf și a mediei zilnice.")
        with col_b6:
            st.download_button("Descarcă PDF", data=generate_pdf(fig4),
                               file_name="peak_ore.pdf", mime="application/pdf", key="dl_peak_ore")
    else:
        st.warning("Nu există date pentru producție pe ore.")

    st.markdown("---")

    st.markdown("### Analiza pattern-ului săptămânal al consumului mediu")
    ordine_zile = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    if not df_filtered.empty:
        df_filtered['zi_saptamanii'] = pd.Categorical(df_filtered['zi_saptamanii'], categories=ordine_zile,
                                                      ordered=True)
        consum_pe_zile = df_filtered.groupby('zi_saptamanii')['consum'].mean().reset_index()
        if not consum_pe_zile.empty and consum_pe_zile['consum'].notna().any():
            mean_value = consum_pe_zile['consum'].mean()
            fig5, ax = plt.subplots(figsize=(12, 6))
            bars = ax.bar(consum_pe_zile['zi_saptamanii'], consum_pe_zile['consum'],
                          color="#9ecae1", edgecolor="#1f77b4", linewidth=2)
            ax.axhline(mean_value, color='black', linestyle='--', label=f'Medie: {mean_value:.0f} MWh')
            ax.set_title("Consumul mediu pe zilele săptămânii", fontsize=16)
            ax.set_xlabel("Ziua săptămânii", fontsize=12)
            ax.set_ylabel("Consum mediu (MWh)", fontsize=12)
            ax.legend()
            for bar in bars:
                h = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2, h + consum_pe_zile['consum'].max() * 0.01,
                        f"{h:.0f}", ha='center', fontsize=10)
            ax.grid(axis='y', linestyle='--', alpha=0.5)
            plt.tight_layout()
            st.pyplot(fig5)

            col_d7, col_b7 = st.columns([4, 1])
            with col_d7:
                st.caption(
                    "Variația consumului mediu în funcție de ziua săptămânii, evidențiind diferențele între zilele lucrătoare și weekend.")
            with col_b7:
                st.download_button("Descarcă PDF", data=generate_pdf(fig5),
                                   file_name="consum_zile.pdf", mime="application/pdf", key="dl_consum_zile")
        else:
            st.warning("Nu există date valide pentru consum pe zilele săptămânii.")
    else:
        st.warning("Nu există date valide pentru consum pe zilele săptămânii.")

# === TAB 5 ===
with tab5:
    st.header("Comparativ producție și consum")
    # 1. Producția medie lunară 2024 vs 2025
    st.markdown("### Comparație interanuală a producției medii lunare (2024-2025)")
    df_prod = df_filtered[df_filtered['an'].isin([2024, 2025])]
    if not df_prod.empty:
        prod_lunar = df_prod.groupby(['an', 'luna'])['productie'].mean().reset_index()
        color_2024 = "#1f77b4"; color_2024_marker = "#9ecae1"
        color_2025 = "#ff7f0e"; color_2025_marker = "#fdd0a2"
        fig6, ax = plt.subplots(figsize=(12, 6))
        for year in [2024, 2025]:
            data_year = prod_lunar[prod_lunar['an'] == year]
            if not data_year.empty:
                ax.plot(data_year['luna'], data_year['productie'], label=f"Anul {year}", linewidth=3,
                        color=color_2024 if year == 2024 else color_2025,
                        marker='o', markersize=9,
                        markerfacecolor=color_2024_marker if year == 2024 else color_2025_marker)
        ax.set_title("Producția medie lunară pentru 2024 și 2025", fontsize=16)
        ax.set_xlabel("Luna", fontsize=12)
        ax.set_ylabel("Producție medie (MWh)", fontsize=12)
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels([luni_dict[i] for i in range(1, 13)], rotation=45)
        ax.grid(True, linestyle='--', alpha=0.5)
        ax.legend()
        plt.tight_layout()
        st.pyplot(fig6)

        col_d8, col_b8 = st.columns([4, 1])
        with col_d8:
            st.caption("Compararea directă a producției medii lunare între anii 2024 și 2025.")
        with col_b8:
            st.download_button("Descarcă PDF", data=generate_pdf(fig6),
                               file_name="productie_lunara_2024_2025.pdf", mime="application/pdf", key="dl_prod_2425")
    else:
        st.warning("Nu există date pentru producție lunară 2024-2025.")

    st.markdown("---")

    # 2. Comparare Producție vs Consum (media zilnică) – graficul pe același ax
    st.markdown("### Analiza sincronizării producție-consum: profilul zilnic mediu")
    df_daily = df_filtered.copy()
    df_daily['day'] = df_daily['date'].dt.date
    daily = df_daily.groupby('day')[['productie', 'consum']].mean().reset_index()
    if not daily.empty:
        fig7, ax = plt.subplots(figsize=(16, 7))
        ax.plot(daily['day'], daily['productie'], color="#52aeef", linewidth=1.8, alpha=0.95,
                label='Producție medie zilnică')
        ax.plot(daily['day'], daily['consum'], color="#ff7f0e", linewidth=1.8, alpha=0.95,
                label='Consum mediu zilnic')
        ax.set_title("Comparare grafică între Consum și Producție (Media zilnică)", fontsize=16)
        ax.set_xlabel("Data", fontsize=12)
        ax.set_ylabel("MWh", fontsize=12)
        ax.grid(True, linestyle='--', alpha=0.4)
        ax.legend(fontsize=12, loc='upper left')
        plt.tight_layout()
        st.pyplot(fig7)

        col_d9, col_b9 = st.columns([4, 1])
        with col_d9:
            st.caption("Suprapunerea producției și consumului mediu zilnic pentru identificarea rapidă a perioadelor de surplus sau deficit.")
        with col_b9:
            st.download_button("Descarcă PDF", data=generate_pdf(fig7),
                               file_name="comparare_prod_cons_zilnic.pdf", mime="application/pdf", key="dl_comp_zilnic")
    else:
        st.warning("Nu există date suficiente pentru compararea zilnică.")

    st.markdown("---")

    # 3. Diferența (soldul) în timp – area plot
    st.markdown("### Reprezentarea temporală a balanței energetice (producție-consum)")
    df_diff = df_filtered.copy()
    df_diff['diferenta'] = df_diff['productie'] - df_diff['consum']
    df_diff = df_diff.sort_values('date')
    if not df_diff.empty:
        fig8, ax = plt.subplots(figsize=(16, 7))
        ax.fill_between(df_diff['date'], df_diff['diferenta'], where=(df_diff['diferenta'] >= 0),
                        color='#52aeef', alpha=0.6, interpolate=True, label='Producție > Consum')
        ax.fill_between(df_diff['date'], df_diff['diferenta'], where=(df_diff['diferenta'] < 0),
                        color='#ff7f0e', alpha=0.6, interpolate=True, label='Consum > Producție')
        ax.axhline(0, color='black', linewidth=1.2)
        ax.set_title("Diferența dintre Producție și Consum în timp", fontsize=16)
        ax.set_xlabel("Data", fontsize=12)
        ax.set_ylabel("Producție - Consum (MWh)", fontsize=12)
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(fontsize=12)
        plt.tight_layout()
        st.pyplot(fig8)

        col_d10, col_b10 = st.columns([4, 1])
        with col_d10:
            st.caption("Reprezintă vizual soldul energetic zilnic: zonele albastre indică excedent, cele portocalii deficit.")
        with col_b10:
            st.download_button("Descarcă PDF", data=generate_pdf(fig8),
                               file_name="sold_productie_consum.pdf", mime="application/pdf", key="dl_sold_timp")
    else:
        st.warning("Nu există date pentru calculul diferenței producție-consum.")

    st.markdown("---")

    # 4. Producție și Consum lunar pe fiecare an
    st.markdown("### Evoluția anuală detaliată a producției și consumului lunar")
    prod_lunar = df_filtered.groupby(['an', 'luna'])['productie'].mean().reset_index()
    cons_lunar = df_filtered.groupby(['an', 'luna'])['consum'].mean().reset_index()
    if not prod_lunar.empty:
        years = sorted(df_filtered['an'].dropna().unique().astype(int))
        fig9, axes = plt.subplots(len(years), 1, figsize=(16, 6 * len(years)), sharex=True)
        if len(years) == 1:
            axes = [axes]

        colors = {'productie': '#1f77b4', 'consum': '#ff7f0e'}
        marker_colors = {'productie': '#a6cfe6', 'consum': '#ffd19b'}

        for idx, year in enumerate(years):
            p = prod_lunar[prod_lunar['an'] == year]
            c = cons_lunar[cons_lunar['an'] == year]
            axes[idx].plot(p['luna'], p['productie'], label='Producție', color=colors['productie'],
                           marker='o', markersize=8, markerfacecolor=marker_colors['productie'])
            axes[idx].plot(c['luna'], c['consum'], label='Consum', color=colors['consum'],
                           marker='o', markersize=8, markerfacecolor=marker_colors['consum'])

            # Etichete valori
            for _, row in p.iterrows():
                axes[idx].text(row['luna'], row['productie'] + (p['productie'].max() * 0.01),
                               f"{row['productie']:.0f}", ha='center', fontsize=10, color="#0d4a77")
            for _, row in c.iterrows():
                axes[idx].text(row['luna'], row['consum'] + (c['consum'].max() * 0.01),
                               f"{row['consum']:.0f}", ha='center', fontsize=10, color="#b55806")

            axes[idx].set_title(f"Producție și Consum lunar - {year}", fontsize=16)
            axes[idx].set_ylabel("MWh")
            axes[idx].legend()
            axes[idx].grid(True, alpha=0.5)
            axes[idx].set_xticks(range(1, 13))
            axes[idx].set_xticklabels([luni_dict[i] for i in range(1, 13)], rotation=45)

        plt.tight_layout()
        st.pyplot(fig9)

        col_d11, col_b11 = st.columns([4, 1])
        with col_d11:
            st.caption("Evoluția lunară detaliată a producției și consumului pentru fiecare an disponibil.")
        with col_b11:
            st.download_button("Descarcă PDF", data=generate_pdf(fig9),
                               file_name="prod_cons_lunar_pe_ani.pdf", mime="application/pdf", key="dl_lunar_ani")
    else:
        st.warning("Nu există date pentru producție/consum lunar pe ani.")

# === FOOTER ===
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: #666; padding: 20px;'>
        <p>Aplicație de analiză energie | Dezvoltat cu Streamlit</p>
    </div>
""", unsafe_allow_html=True)