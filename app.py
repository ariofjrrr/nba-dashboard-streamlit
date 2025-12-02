# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from difflib import get_close_matches

st.set_page_config(
    page_title="NBA Official — Player Performance Dashboard",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- CSS (NBA Official style) ----------
st.markdown("""
<style>
[data-testid="stAppViewContainer"] {
  background: linear-gradient(180deg, #0b1020 0%, #07102a 100%);
  color: #ffffff;
}
.logo { width:64px;height:64px;border-radius:12px;background:linear-gradient(135deg,#17408B,#E1162D);display:flex;align-items:center;justify-content:center;font-weight:800;font-size:22px; }
.big-title{ font-size:28px;font-weight:800;color:white;margin-bottom:0px;}
.small-title{ color:#cfe3ff;margin-top:0px;margin-bottom:6px;}
.metric-card{ background: linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01)); border-radius:12px; padding:14px; box-shadow:0 6px 18px rgba(0,0,0,0.5); color:#fff; border:1px solid rgba(255,255,255,0.04); }
.metric-value{ font-size:20px; font-weight:800; color:#fff; }
.metric-label{ font-size:12px; color:#cfe3ff; }
.stButton>button { background: linear-gradient(90deg,#17408B,#E1162D) !important; color:white; border-radius:8px; padding:8px 12px; border:none; }
[data-testid="stDataFrameContainer"] { background: rgba(255,255,255,0.02); border-radius:8px; padding:8px; }
.small-muted { color:#9fb7ff; font-size:12px; }
</style>
""", unsafe_allow_html=True)

# ---------- Header ----------
colh1, colh2 = st.columns([0.08, 1])
with colh1:
    st.markdown('<div class="logo">NBA</div>', unsafe_allow_html=True)
with colh2:
    st.markdown('<p class="big-title">NBA Official — Player Performance Dashboard</p>', unsafe_allow_html=True)
    st.markdown('<p class="small-title">Upload dataset CSV (Kaggle atau sumber lain). App akan otomatis menyesuaikan kolom.</p>', unsafe_allow_html=True)

st.markdown("---")

# ---------- Utility: fuzzy mapping ----------
COMMON_NAMES = {
    # expected_name : list of synonyms likely in various datasets
    "name": ["player", "player_name", "name", "playername", "full_name"],
    "games played": ["gp", "games", "games_played", "g"],
    "min": ["mp", "min", "minutes", "mpg", "minutes_played"],
    "PTS": ["pts", "points", "ppg"],
    "fgm": ["fgm", "fg_made", "field_goals_made"],
    "fga": ["fga", "fg_a", "field_goals_attempted"],
    "fg%": ["fg%", "fg_pct", "fg_percentage"],
    "3pm": ["3pm", "fg3m", "fg3_made", "three_pm", "3p_made"],
    "3pa": ["3pa", "fg3a", "three_pa", "3p_a"],
    "3p%": ["3p%", "fg3_pct", "3p_pct"],
    "ftm": ["ftm", "ft_made", "ft_m"],
    "fta": ["fta", "ft_attempts", "ft_a"],
    "ft%": ["ft%", "ft_pct", "ft_percentage"],
    "Oreb": ["oreb", "orebs", "off_reb", "offensive_rebounds"],
    "dreb": ["dreb", "d_reb", "def_reb", "defensive_rebounds"],
    "reb": ["reb", "rebounds", "trb"],
    "ast": ["ast", "assists"],
    "stl": ["stl", "steals"],
    "BLK": ["blk", "blocks"],
    "tov": ["tov", "turnovers"],
    "pf": ["pf", "fouls", "personal_fouls"],
    "eff": ["eff", "efficiency", "player_efficiency"],
    "ast/tov": ["ast/tov", "ast_to", "ast_tov_ratio", "ast_tov"],
    "age": ["age"],
    "birth_place": ["birth_place", "birthplace", "birth_place_city"],
    "birthdate": ["birthdate", "born", "date_of_birth", "dob"],
    "collage": ["college", "collage", "school"],
    "experience": ["experience", "exp", "seasons"],
    "height": ["height"],
    "pos": ["pos","position"],
    "team": ["team","team_name","tm"],
    "weight": ["weight","wt"],
    "bmi": ["bmi"]
}

def fuzzy_map_columns(df_cols):
    df_cols_l = [c.lower() for c in df_cols]
    mapping = {}
    available = set(df_cols)
    for expect, syns in COMMON_NAMES.items():
        found = None
        # try exact matches in various forms
        for syn in syns:
            # exact lowercase match
            for col in df_cols:
                if col.lower() == syn.lower():
                    found = col
                    break
            if found: break
        if not found:
            # try close matching with difflib
            candidates = get_close_matches(expect.lower(), df_cols_l, n=1, cutoff=0.8)
            if candidates:
                # pick original column name matching candidate
                for col in df_cols:
                    if col.lower() == candidates[0]:
                        found = col
                        break
        if not found:
            # try searching substrings
            for col in df_cols:
                col_l = col.lower()
                for syn in syns:
                    if syn.lower() in col_l or col_l in syn.lower():
                        found = col
                        break
                if found: break
        if found:
            mapping[expect] = found
            available.discard(found)
    return mapping

# ---------- Upload ----------
uploaded = st.file_uploader("Upload CSV dataset (Kaggle / exported). App akan mencoba mapping otomatis kolom", type=["csv"])
if uploaded:
    try:
        df_raw = pd.read_csv(uploaded)
    except Exception as e:
        st.error(f"Gagal membaca CSV: {e}")
        st.stop()
else:
    st.info("Tidak ada file diupload. Untuk demo gunakan dataset contoh (klik 'Use sample data').")
    if st.button("Use sample data"):
        # create sample as fallback (same format as earlier discussed)
        df_raw = pd.DataFrame([
            ["LeBron James","LAL", 67, 35.0, 27, 10.4, 20.5, 0.51, 2.2, 6.3, 0.35, 4.6, 6.1, 0.75, 1.1, 6.9, 8.0, 8.5, 1.2, 0.6, 3.5, 1.8, 29.5, 2.4, 39,"Akron, OH","1984-12-30","None",21,"6-9","SF",250,26.1],
            ["Stephen Curry","GSW", 74, 34.2, 30, 10.2, 21.7, 0.47, 5.1, 12.2, 0.42, 4.3, 4.6, 0.93, 0.5, 4.1, 4.6, 6.3, 1.2, 0.4, 3.1, 2.0, 28.7, 2.0, 36,"Akron, OH","1988-03-14","Davidson",15,"6-3","PG",185,23.1],
            ["Kevin Durant","PHX", 72, 36.5, 28, 10.8, 19.4, 0.56, 2.7, 6.2, 0.44, 4.2, 4.8, 0.88, 0.7, 6.0, 6.7, 5.4, 0.9, 1.2, 3.3, 2.1, 30.4, 1.6, 36,"Washington, D.C.","1988-09-29","Texas",17,"6-10","SF",240,24.8],
        ],
        columns=["name","team","games played","min","PTS","fgm","fga","fg%","3pm","3pa","3p%","ftm","fta","ft%","Oreb","dreb","reb","ast","stl","BLK","tov","pf","eff","ast/tov","age","birth_place","birthdate","collage","experience","height","pos","weight","bmi"])
    else:
        st.stop()

# show raw preview
st.subheader("Preview (raw uploaded file)")
st.dataframe(df_raw.head(6))

# do fuzzy map
mapping = fuzzy_map_columns(df_raw.columns)

st.subheader("Automatic column mapping")
st.write("Sistem mencocokkan nama kolom dataset ke format yang diinginkan. Periksa dan ubah jika perlu.")
# show mapping and allow manual override
col_overrides = {}
for expected in [
    "name","games played","min","PTS","fgm","fga","fg%","3pm","3pa","3p%",
    "ftm","fta","ft%","Oreb","dreb","reb","ast","stl","BLK","tov","pf",
    "eff","ast/tov","age","birth_place","birthdate","collage","experience",
    "height","pos","team","weight","bmi"
]:
    detected = mapping.get(expected, None)
    # options: None + all columns + detected
    options = ["-- None --"] + list(df_raw.columns)
    default = detected if detected in df_raw.columns else "-- None --"
    sel = st.selectbox(f"{expected}", options, index=options.index(default) if default in options else 0, key=f"map_{expected}")
    if sel != "-- None --":
        col_overrides[expected] = sel

st.write("Mapping final (preview):")
st.table(pd.DataFrame.from_dict(col_overrides, orient="index", columns=["mapped_to"]))

# build cleaned DF using mapping
clean_cols = {v:k for k,v in col_overrides.items()}  # reversed: original_col -> desired_name
df = df_raw.rename(columns=clean_cols).copy()

# ensure all desired columns exist in df (if not, will be missing)
desired = [
    "name","games played","min","PTS","fgm","fga","fg%","3pm","3pa","3p%",
    "ftm","fta","ft%","Oreb","dreb","reb","ast","stl","BLK","tov","pf",
    "eff","ast/tov","age","birth_place","birthdate","collage","experience",
    "height","pos","team","weight","bmi"
]
# create missing columns as NA
for c in desired:
    if c not in df.columns:
        df[c] = pd.NA

# Try compute some derived columns if missing
if df["eff"].isna().all():
    # simple efficiency estimate if possible: Points + Rebounds + Assists + Steals + Blocks - Turnovers
    possible = True
    for req in ["PTS","reb","ast","stl","BLK","tov"]:
        if req not in df.columns:
            possible = False
    if possible:
        try:
            df["eff"] = df["PTS"].fillna(0) + df["reb"].fillna(0) + df["ast"].fillna(0) + df["stl"].fillna(0) + df["BLK"].fillna(0) - df["tov"].fillna(0)
            st.info("Kolom 'eff' dihitung secara sederhana dari PTS+reb+ast+stl+BLK-tov")
        except Exception:
            pass

# cast numeric columns where possible
num_cols = ["games played","min","PTS","fgm","fga","fg%","3pm","3pa","3p%","ftm","fta","ft%","Oreb","dreb","reb","ast","stl","BLK","tov","pf","eff","ast/tov","age","weight","bmi"]
for c in num_cols:
    if c in df.columns:
        try:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        except Exception:
            pass

# ---------- Filters ----------
st.sidebar.header("Filters")
teams = sorted(df["team"].dropna().unique()) if not df["team"].isna().all() else []
positions = sorted(df["pos"].dropna().unique()) if not df["pos"].isna().all() else []
team_sel = st.sidebar.multiselect("Team", teams, default=teams[:5])
pos_sel = st.sidebar.multiselect("Position", positions, default=positions[:5])
min_games = st.sidebar.slider("Min Games Played", 0, int(df["games played"].dropna().max()) if df["games played"].notna().any() else 0, 0)
search_name = st.sidebar.text_input("Search name contains")

df_filtered = df.copy()
if team_sel:
    df_filtered = df_filtered[df_filtered["team"].isin(team_sel)]
if pos_sel:
    df_filtered = df_filtered[df_filtered["pos"].isin(pos_sel)]
if df_filtered["games played"].notna().any():
    df_filtered = df_filtered[df_filtered["games played"] >= min_games]
if search_name:
    df_filtered = df_filtered[df_filtered["name"].str.contains(search_name, case=False, na=False)]

# ---------- Top metrics ----------
st.markdown("### Quick Metrics")
m1, m2, m3, m4 = st.columns(4)
with m1:
    val = int(len(df_filtered))
    st.markdown(f'<div class="metric-card"><div class="metric-label">Players</div><div class="metric-value">{val}</div></div>', unsafe_allow_html=True)
with m2:
    mean_pts = df_filtered["PTS"].mean() if "PTS" in df_filtered.columns and df_filtered["PTS"].notna().any() else 0
    st.markdown(f'<div class="metric-card"><div class="metric-label">AVG PTS</div><div class="metric-value">{mean_pts:.1f}</div></div>', unsafe_allow_html=True)
with m3:
    mean_reb = df_filtered["reb"].mean() if "reb" in df_filtered.columns and df_filtered["reb"].notna().any() else 0
    st.markdown(f'<div class="metric-card"><div class="metric-label">AVG REB</div><div class="metric-value">{mean_reb:.1f}</div></div>', unsafe_allow_html=True)
with m4:
    mean_ast = df_filtered["ast"].mean() if "ast" in df_filtered.columns and df_filtered["ast"].notna().any() else 0
    st.markdown(f'<div class="metric-card"><div class="metric-label">AVG AST</div><div class="metric-value">{mean_ast:.1f}</div></div>', unsafe_allow_html=True)

st.markdown("---")

# ---------- Charts ----------
left, right = st.columns([2,1])

with left:
    st.subheader("Top Scorers — Bar Chart")
    if df_filtered["PTS"].notna().any():
        top10 = df_filtered.sort_values("PTS", ascending=False).head(10)
        fig = px.bar(top10, x="name", y="PTS", color="team",
                     title="Top 10 Pencetak Poin",
                     labels={"name":"Player","PTS":"Points"})
        fig.update_layout(template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Kolom PTS tidak tersedia.")

    st.markdown("### Player Comparison — Radar")
    players_list = st.multiselect("Select players (max 3)", df_filtered["name"].unique(), default=list(df_filtered["name"].unique()[:2]), max_selections=3)
    radar_metrics = [m for m in ["PTS","reb","ast","stl","BLK"] if m in df_filtered.columns]
    if players_list and radar_metrics:
        fig_radar = go.Figure()
        for p in players_list:
            row = df_filtered[df_filtered["name"] == p].iloc[0]
            values = [float(row[m]) if pd.notna(row[m]) else 0 for m in radar_metrics]
            fig_radar.add_trace(go.Scatterpolar(r=values, theta=radar_metrics, fill='toself', name=p))
        fig_radar.update_layout(template="plotly_dark", polar=dict(radialaxis=dict(visible=True)))
        st.plotly_chart(fig_radar, use_container_width=True)
    else:
        st.info("Pilih pemain dan pastikan dataset memiliki minimal salah satu dari: " + ", ".join(radar_metrics))

with right:
    st.subheader("Advanced Stats")
    if "eff" in df_filtered.columns and df_filtered["eff"].notna().any():
        fig_eff = px.histogram(df_filtered, x="eff", nbins=12, title="Efficiency Distribution")
        fig_eff.update_layout(template="plotly_dark")
        st.plotly_chart(fig_eff, use_container_width=True)
    else:
        st.info("Kolom 'eff' tidak tersedia atau kosong. App berusaha menghitung 'eff' jika memungkinkan during mapping.")

    st.markdown("### Quick Filters")
    st.write("Teams: " + (", ".join(team_sel) if team_sel else "All"))
    st.write("Positions: " + (", ".join(pos_sel) if pos_sel else "All"))
    if st.button("Reset Filters"):
        st.experimental_rerun()

st.markdown("---")

# ---------- Table and download ----------
st.subheader("Player Data Table (mapped & filtered)")
st.dataframe(df_filtered.reset_index(drop=True), use_container_width=True)

csv = df_filtered.to_csv(index=False).encode("utf-8")
st.download_button("Download Filtered CSV", csv, "nba_filtered_mapped.csv", "text/csv")

st.markdown("---")
st.markdown('<p class="small-muted">Jika mapping otomatis salah => ubah pilihan pemetaan di panel mapping atas. Untuk fitur advanced (PER, TS%, Usage%) upload dataset dengan FGA, FTA, 3PA, etc.</p>', unsafe_allow_html=True)