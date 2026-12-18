import json
import sqlite3
from datetime import datetime
from pathlib import Path
from visuals import MACRO_COLOR_MAP, MACRO_SOUND_VISUALS, get_sound_visual

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "sound_memory.db"

st.set_page_config(
    page_title="Ambient Sound Memory — Dashboard",
    page_icon="🎧",
    layout="wide",
)

# CSS global alinhado exatamente ao design do Palco Sonoro
st.markdown(
    """
    <style>
      html, body, [class*="css"], .stApp {
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
        background-color: #0f172a !important;
        color: #f8fafc !important;
      }

      /* Fundo principal e barra superior */
      .stApp {
        background: radial-gradient(circle at top center, #172554 0%, #0f172a 42%) !important;
      }
      header[data-testid="stHeader"] {
        background-color: rgba(15, 23, 42, 0.85) !important;
        border-bottom: 1px solid #1e293b;
      }

      /* Sidebar */
      section[data-testid="stSidebar"] {
        background-color: #0b1220 !important;
        border-right: 1px solid #334155 !important;
      }
      section[data-testid="stSidebar"] label,
      section[data-testid="stSidebar"] .stMarkdown {
        color: #cbd5e1 !important;
      }

      /* Títulos e legendas */
      h1, h2, h3 {
        color: #f8fafc !important;
        font-weight: 800 !important;
        letter-spacing: -0.01em;
      }
      .stCaption, [data-testid="stCaptionContainer"] {
        color: #94a3b8 !important;
        font-size: 0.92rem !important;
      }

      /* Cartões de KPI (st.metric) */
      div[data-testid="stMetric"] {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 16px 18px;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.28);
      }
      div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
      }
      div[data-testid="stMetricValue"] {
        color: #f8fafc !important;
        font-size: 1.7rem !important;
        font-weight: 800 !important;
      }

      /* Abas (st.tabs) */
      button[data-baseweb="tab"] {
        background-color: #1e293b !important;
        color: #94a3b8 !important;
        border: 1px solid #334155 !important;
        border-radius: 10px 10px 0 0 !important;
        padding: 8px 18px !important;
        font-weight: 700 !important;
        margin-right: 6px !important;
      }
      button[data-baseweb="tab"][aria-selected="true"] {
        background-color: #0f172a !important;
        color: #38bdf8 !important;
        border-color: #38bdf8 !important;
      }

      /* Botões */
      .stButton > button {
        background-color: #1e293b !important;
        color: #f8fafc !important;
        border: 1px solid #334155 !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        transition: all 0.2s ease;
      }
      .stButton > button:hover {
        border-color: #38bdf8 !important;
        color: #38bdf8 !important;
        background-color: #0f172a !important;
      }

      /* Inputs, Selectboxes e Multiselects */
      div[data-baseweb="select"] > div {
        background-color: #1e293b !important;
        border: 1px solid #334155 !important;
        border-radius: 10px !important;
        color: #f8fafc !important;
      }

      /* Cartão visual em volta dos gráficos Plotly */
      div[data-testid="stPlotlyChart"] {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 10px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
      }

      /* Tabelas (st.dataframe) */
      div[data-testid="stDataFrame"] {
        border: 1px solid #334155;
        border-radius: 14px;
        overflow: hidden;
      }

      hr {
        border-color: #334155 !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# Figuras e cores por classe específica do YAMNet (prioridade)


 

PLOTLY_DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#0f172a",
    font=dict(
        family="system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
        color="#f8fafc",
        size=13,
    ),
    margin=dict(l=16, r=16, t=24, b=16),
    legend=dict(
        bgcolor="rgba(15, 23, 42, 0.7)",
        bordercolor="#334155",
        borderwidth=1,
    ),
)




@st.cache_data(ttl=15)
def load_data(db_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not db_path.exists():
        return pd.DataFrame(), pd.DataFrame()

    with sqlite3.connect(db_path) as conn:
        sessions = pd.read_sql_query(
            "SELECT * FROM capture_sessions ORDER BY id DESC", conn
        )
        events = pd.read_sql_query(
            """
            SELECT
                e.*,
                s.session_name,
                s.location_name,
                s.neighborhood,
                s.environment_type,
                s.mic_position,
                s.weather,
                s.started_at,
                s.ended_at
            FROM sound_events e
            JOIN capture_sessions s ON s.id = e.session_id
            ORDER BY e.id ASC
            """,
            conn,
        )
    return sessions, events


def build_frames(session_events: pd.DataFrame) -> list[dict]:
    if session_events.empty:
        return []

    local_tz = datetime.now().astimezone().tzinfo
    work = session_events.copy()
    dt_local = pd.to_datetime(work["timestamp_utc"], utc=True).dt.tz_convert(local_tz)
    work["dt_label"] = dt_local.dt.strftime("%d/%m/%Y %H:%M:%S")
    work["time_only"] = dt_local.dt.strftime("%H:%M:%S")
    work["date_only"] = dt_local.dt.strftime("%d/%m/%Y")

    frames: list[dict] = []
    for _, group in work.groupby("timestamp_utc", sort=True):
        ordered = group.sort_values("score", ascending=False)
        top = ordered.iloc[0]
        icon, label, color = get_sound_visual(top["raw_category"], top["macro_category"])

        others = []
        for row in ordered.iloc[1:].itertuples():
            o_icon, o_label, o_color = get_sound_visual(
                row.raw_category, row.macro_category
            )
            others.append(
                {
                    "icon": o_icon,
                    "label": o_label,
                    "raw": row.raw_category,
                    "score": int(round(row.score * 100)),
                    "color": o_color,
                }
            )

        frames.append(
            {
                "dt_label": top["dt_label"],
                "time_only": top["time_only"],
                "date_only": top["date_only"],
                "icon": icon,
                "label": label,
                "raw": top["raw_category"],
                "macro": top["macro_category"],
                "score": int(round(top["score"] * 100)),
                "rms_db": round(float(top["rms_db"]), 1) if pd.notna(top["rms_db"]) else -60.0,
                "color": color,
                "others": others,
            }
        )
    return frames


def render_ludic_player(session_meta: dict, frames: list[dict]) -> None:
    frames_json = json.dumps(frames, ensure_ascii=False)
    start_str = frames[0]["dt_label"]
    end_str = frames[-1]["dt_label"]
    title = f"#{session_meta['id']} — {session_meta['session_name']}"
    subtitle = f"📍 {session_meta['location_name']}"
    if session_meta.get("neighborhood"):
        subtitle += f" ({session_meta['neighborhood']})"
    if session_meta.get("weather"):
        subtitle += f" • 🌤️ {session_meta['weather']}"

    html_code = f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
    <meta charset="UTF-8" />
    <style>
      * {{ box-sizing: border-box; font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif; }}
      body {{ margin: 0; padding: 4px; background: transparent; color: #f8fafc; }}
      .stage-wrapper {{
        background: radial-gradient(circle at top, #1e293b 0%, #0f172a 75%);
        border: 1px solid #334155;
        border-radius: 20px;
        padding: 22px;
        box-shadow: 0 12px 32px rgba(0,0,0,0.35);
      }}
      .header {{
        display: flex; justify-content: space-between; align-items: center;
        flex-wrap: wrap; gap: 10px; margin-bottom: 18px;
      }}
      .title {{ font-size: 1.2rem; font-weight: 700; margin: 0; }}
      .sub {{ font-size: 0.9rem; color: #94a3b8; margin-top: 2px; }}
      .range-pill {{
        background: #0f172a; border: 1px solid #334155; border-radius: 999px;
        padding: 6px 14px; font-size: 0.82rem; color: #cbd5e1;
      }}
      .hero {{
        display: grid; grid-template-columns: 220px 1fr; gap: 24px;
        align-items: center; padding: 18px; border-radius: 16px;
        background: rgba(15, 23, 42, 0.7); border: 1px solid #1e293b;
      }}
      @media (max-width: 680px) {{
        .hero {{ grid-template-columns: 1fr; text-align: center; }}
      }}
      .orb-container {{
        display: flex; justify-content: center; align-items: center; position: relative;
        height: 180px;
      }}
      .orb-ring {{
        position: absolute; width: 155px; height: 155px; border-radius: 50%;
        opacity: 0.25; transition: transform 0.35s ease, background 0.35s ease;
        animation: pulseRing 1.8s infinite ease-in-out;
      }}
      .orb-core {{
        width: 126px; height: 126px; border-radius: 50%;
        display: flex; justify-content: center; align-items: center;
        font-size: 4.2rem; background: #0f172a; border: 4px solid #38bdf8;
        box-shadow: 0 0 28px rgba(56, 189, 248, 0.35);
        z-index: 2; transition: all 0.3s ease;
      }}
      @keyframes pulseRing {{
        0%, 100% {{ transform: scale(0.95); opacity: 0.22; }}
        50% {{ transform: scale(1.16); opacity: 0.42; }}
      }}
      .clock {{
        font-size: 2rem; font-weight: 800; letter-spacing: 1px;
        font-variant-numeric: tabular-nums;
      }}
      .date-small {{ font-size: 0.9rem; color: #94a3b8; margin-left: 8px; font-weight: 500; }}
      .sound-title {{ font-size: 1.7rem; font-weight: 800; margin: 6px 0 4px; }}
      .sound-raw {{ font-size: 0.9rem; color: #94a3b8; }}
      .metrics-row {{
        display: flex; gap: 12px; flex-wrap: wrap; margin-top: 12px; align-items: center;
      }}
      .pill {{
        background: #1e293b; border: 1px solid #334155; border-radius: 10px;
        padding: 5px 11px; font-size: 0.85rem; font-weight: 600;
      }}
      .eq-bars {{
        display: inline-flex; align-items: flex-end; gap: 3px; height: 22px; margin-left: 6px;
      }}
      .eq-bar {{
        width: 4px; border-radius: 3px; background: #38bdf8; transition: height 0.25s ease;
      }}
      .others-row {{ margin-top: 12px; display: flex; gap: 8px; flex-wrap: wrap; }}
      .other-chip {{
        background: rgba(30, 41, 59, 0.9); border: 1px solid #334155;
        border-radius: 999px; padding: 4px 10px; font-size: 0.8rem; color: #e2e8f0;
      }}
      .controls {{
        display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
        margin-top: 18px; padding: 12px 14px; background: #0f172a;
        border-radius: 14px; border: 1px solid #334155;
      }}
      button {{
        background: #22c55e; color: #052e16; border: none; border-radius: 10px;
        padding: 8px 16px; font-weight: 700; cursor: pointer; font-size: 0.9rem;
      }}
      button.secondary {{ background: #334155; color: #f8fafc; }}
      select {{
        background: #1e293b; color: #f8fafc; border: 1px solid #475569;
        border-radius: 8px; padding: 7px 10px; font-size: 0.88rem;
      }}
      .scrubber {{ flex: 1; min-width: 180px; accent-color: #38bdf8; cursor: pointer; }}
      .counter {{ font-size: 0.85rem; color: #94a3b8; font-variant-numeric: tabular-nums; }}
      .reel-title {{
        font-size: 0.85rem; color: #94a3b8; margin: 18px 0 8px; text-transform: uppercase;
        letter-spacing: 0.06em;
      }}
      .reel {{
        display: flex; gap: 10px; overflow-x: auto; padding-bottom: 8px;
        scroll-behavior: smooth;
      }}
      .reel::-webkit-scrollbar {{ height: 6px; }}
      .reel::-webkit-scrollbar-thumb {{ background: #334155; border-radius: 4px; }}
      .reel-card {{
        min-width: 108px; background: #0f172a; border: 1px solid #334155;
        border-radius: 12px; padding: 10px 8px; text-align: center;
        cursor: pointer; transition: all 0.2s ease; flex-shrink: 0;
      }}
      .reel-card.active {{
        transform: translateY(-4px) scale(1.04);
        background: #1e293b;
        box-shadow: 0 6px 18px rgba(0,0,0,0.4);
      }}
      .reel-icon {{ font-size: 1.9rem; line-height: 1.2; }}
      .reel-time {{ font-size: 0.78rem; color: #cbd5e1; margin-top: 4px; font-variant-numeric: tabular-nums; }}
      .reel-name {{
        font-size: 0.72rem; color: #94a3b8; white-space: nowrap;
        overflow: hidden; text-overflow: ellipsis; margin-top: 2px;
      }}
    </style>
    </head>
    <body>
      <div class="stage-wrapper">
        <div class="header">
          <div>
            <div class="title">{title}</div>
            <div class="sub">{subtitle}</div>
          </div>
          <div class="range-pill">🕒 {start_str} &nbsp;➜&nbsp; {end_str}</div>
        </div>

        <div class="hero">
          <div class="orb-container">
            <div id="orbRing" class="orb-ring"></div>
            <div id="orbCore" class="orb-core">🎧</div>
          </div>
          <div>
            <div>
              <span id="clockTime" class="clock">--:--:--</span>
              <span id="clockDate" class="date-small">--/--/----</span>
            </div>
            <div id="soundTitle" class="sound-title">Carregando...</div>
            <div id="soundRaw" class="sound-raw"></div>
            <div class="metrics-row">
              <span id="scorePill" class="pill">Confiança: --%</span>
              <span id="dbPill" class="pill">Volume: -- dBFS</span>
              <div class="eq-bars" id="eqBars">
                <div class="eq-bar"></div><div class="eq-bar"></div>
                <div class="eq-bar"></div><div class="eq-bar"></div>
                <div class="eq-bar"></div>
              </div>
            </div>
            <div id="othersRow" class="others-row"></div>
          </div>
        </div>

        <div class="controls">
          <button id="btnPlay">⏸ Pausar</button>
          <button id="btnLoop" class="secondary">🔁 Loop: ON</button>
          <select id="speedSelect" title="Velocidade de circulação">
            <option value="2000">0.5x (Lento)</option>
            <option value="1000" selected>1x (Real ~1s)</option>
            <option value="500">2x</option>
            <option value="250">4x</option>
            <option value="125">8x (Rápido)</option>
          </select>
          <input id="scrubber" class="scrubber" type="range" min="0" max="0" value="0" />
          <span id="counter" class="counter">0 / 0</span>
        </div>

        <div class="reel-title">Linha de Amostragens (clique em qualquer cartão para saltar)</div>
        <div id="reel" class="reel"></div>
      </div>

      <script>
        const frames = {frames_json};
        let idx = 0;
        let isPlaying = true;
        let loopEnabled = true;
        let intervalMs = 1000;
        let timer = null;

        const orbRing = document.getElementById("orbRing");
        const orbCore = document.getElementById("orbCore");
        const clockTime = document.getElementById("clockTime");
        const clockDate = document.getElementById("clockDate");
        const soundTitle = document.getElementById("soundTitle");
        const soundRaw = document.getElementById("soundRaw");
        const scorePill = document.getElementById("scorePill");
        const dbPill = document.getElementById("dbPill");
        const othersRow = document.getElementById("othersRow");
        const eqBars = document.querySelectorAll(".eq-bar");
        const scrubber = document.getElementById("scrubber");
        const counter = document.getElementById("counter");
        const reel = document.getElementById("reel");
        const btnPlay = document.getElementById("btnPlay");
        const btnLoop = document.getElementById("btnLoop");
        const speedSelect = document.getElementById("speedSelect");

        scrubber.max = Math.max(0, frames.length - 1);

        const cards = frames.map((f, i) => {{
          const el = document.createElement("div");
          el.className = "reel-card";
          el.innerHTML = `
            <div class="reel-icon">${{f.icon}}</div>
            <div class="reel-time">${{f.time_only}}</div>
            <div class="reel-name">${{f.label}}</div>
          `;
          el.onclick = () => {{
            idx = i;
            renderFrame(idx);
          }};
          reel.appendChild(el);
          return el;
        }});

        function renderFrame(i) {{
          if (!frames.length) return;
          const f = frames[i];

          orbCore.textContent = f.icon;
          orbCore.style.borderColor = f.color;
          orbCore.style.boxShadow = `0 0 30px ${{f.color}}66`;
          orbRing.style.background = f.color;

          clockTime.textContent = f.time_only;
          clockDate.textContent = f.date_only;
          soundTitle.textContent = f.label;
          soundTitle.style.color = f.color;
          soundRaw.textContent = `YAMNet: ${{f.raw}} • Macro: ${{f.macro}}`;
          scorePill.textContent = `Confiança: ${{f.score}}%`;
          dbPill.textContent = `Volume: ${{f.rms_db}} dBFS`;

          const norm = Math.max(0.1, Math.min(1, (f.rms_db + 70) / 60));
          const pattern = [0.6, 1.0, 0.85, 0.95, 0.5];
          eqBars.forEach((bar, bIdx) => {{
            const h = Math.max(4, Math.round(norm * pattern[bIdx] * 22));
            bar.style.height = `${{h}}px`;
            bar.style.background = f.color;
          }});

          othersRow.innerHTML = f.others.length
            ? f.others.map(o =>
                `<span class="other-chip" style="border-color:${{o.color}}66">${{o.icon}} ${{o.label}} (${{o.score}}%)</span>`
              ).join("")
            : `<span style="font-size:0.8rem;color:#64748b">Som único predominante nesta janela</span>`;

          scrubber.value = i;
          counter.textContent = `${{i + 1}} / ${{frames.length}}`;

          cards.forEach((c, cIdx) => {{
            if (cIdx === i) {{
              c.classList.add("active");
              c.style.borderColor = f.color;
              c.scrollIntoView({{ behavior: "smooth", inline: "center", block: "nearest" }});
            }} else {{
              c.classList.remove("active");
              c.style.borderColor = "#334155";
            }}
          }});
        }}

        function startTimer() {{
          stopTimer();
          timer = setInterval(() => {{
            if (!isPlaying || !frames.length) return;
            if (idx < frames.length - 1) {{
              idx++;
            }} else if (loopEnabled) {{
              idx = 0;
            }} else {{
              isPlaying = false;
              btnPlay.textContent = "▶ Reproduzir";
              return;
            }}
            renderFrame(idx);
          }}, intervalMs);
        }}

        function stopTimer() {{
          if (timer) {{ clearInterval(timer); timer = null; }}
        }}

        btnPlay.onclick = () => {{
          isPlaying = !isPlaying;
          btnPlay.textContent = isPlaying ? "⏸ Pausar" : "▶ Reproduzir";
        }};

        btnLoop.onclick = () => {{
          loopEnabled = !loopEnabled;
          btnLoop.textContent = loopEnabled ? "🔁 Loop: ON" : "🔁 Loop: OFF";
        }};

        speedSelect.onchange = () => {{
          intervalMs = parseInt(speedSelect.value, 10);
          startTimer();
        }};

        scrubber.oninput = () => {{
          idx = parseInt(scrubber.value, 10);
          renderFrame(idx);
        }};

        renderFrame(0);
        startTimer();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=620, scrolling=False)

def render_24h_clock(events_df: pd.DataFrame) -> None:
    hours = list(range(24))
    angles = [h * 15 for h in hours]
    counts: list[int] = []
    colors: list[str] = []
    icons: list[str] = []
    hover_texts: list[str] = []

    for h in hours:
        hdf = events_df[events_df["hour_local"] == h]
        total = len(hdf)
        counts.append(total)

        if total > 0:
            top_raw = hdf["raw_category"].value_counts().idxmax()
            top_macro = hdf[hdf["raw_category"] == top_raw]["macro_category"].iloc[0]
            icon, label, color = get_sound_visual(top_raw, top_macro)
            avg_db = hdf["rms_db"].mean()

            colors.append(color)
            icons.append(icon)
            hover_texts.append(
                f"<b>{h:02d}:00 – {h:02d}:59</b><br>"
                f"{icon} Predominante: <b>{label}</b> ({top_raw})<br>"
                f"Detecções: {total}<br>"
                f"Volume médio: {avg_db:.1f} dBFS"
            )
        else:
            colors.append("#1e293b")
            icons.append("")
            hover_texts.append(f"<b>{h:02d}:00 – {h:02d}:59</b><br>Sem capturas")

    max_count = max(counts) if max(counts) > 0 else 1
    icon_radii = [c + max_count * 0.16 if c > 0 else None for c in counts]

    fig = go.Figure()

    fig.add_trace(
        go.Barpolar(
            r=counts,
            theta=angles,
            width=[13] * 24,
            marker=dict(color=colors, line=dict(color="#0f172a", width=1.5)),
            opacity=0.88,
            hovertext=hover_texts,
            hoverinfo="text",
            showlegend=False,
        )
    )

    fig.add_trace(
        go.Scatterpolar(
            r=icon_radii,
            theta=angles,
            mode="text",
            text=icons,
            textfont=dict(size=20),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    fig.update_layout(
        **PLOTLY_DARK_LAYOUT,
        height=480,
        polar=dict(
            bgcolor="#0f172a",
            radialaxis=dict(
                visible=True,
                range=[0, max_count * 1.32],
                gridcolor="#1e293b",
                linecolor="#334155",
                showticklabels=False,
            ),
            angularaxis=dict(
                tickmode="array",
                tickvals=angles,
                ticktext=[f"{h:02d}h" for h in hours],
                direction="clockwise",
                rotation=90,
                gridcolor="#1e293b",
                linecolor="#334155",
                tickfont=dict(color="#cbd5e1", size=12),
            ),
        ),
    )

    st.plotly_chart(fig, use_container_width=True)

# ========================
# INTERFACE PRINCIPAL
# ========================
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.title("🎧 Ambient Sound Memory")
    st.caption("Histórico acústico dia a dia, hora a hora e minuto a minuto")
with col_refresh:
    st.write("")
    if st.button("🔄 Atualizar", use_container_width=True):
        st.cache_data.clear()

sessions_df, events_df = load_data(DB_PATH)

if sessions_df.empty:
    st.warning(
        f"Nenhum dado encontrado em `{DB_PATH}`. "
        "Inicie uma sessão de captura pelo servidor FastAPI primeiro."
    )
    st.stop()

# --- Sidebar: Filtros Globais ---
st.sidebar.header("🎛️ Filtros")

locations = sorted(sessions_df["location_name"].dropna().unique().tolist())
selected_locations = st.sidebar.multiselect(
    "Local de captura",
    options=locations,
    default=locations,
)

filtered_sessions = sessions_df[
    sessions_df["location_name"].isin(selected_locations)
]

session_options = {
    f"#{row.id} — {row.session_name} ({row.location_name} | {row.started_at[:16]})": row.id
    for row in filtered_sessions.itertuples()
}

selected_session_labels = st.sidebar.multiselect(
    "Sessões de captura",
    options=list(session_options.keys()),
    default=list(session_options.keys()),
)
selected_session_ids = [session_options[lbl] for lbl in selected_session_labels]

df = events_df[events_df["session_id"].isin(selected_session_ids)].copy()

if df.empty:
    st.info("Nenhum evento sonoro registrado para os filtros selecionados.")
    st.stop()

all_macros = sorted(df["macro_category"].unique().tolist())
selected_macros = st.sidebar.multiselect(
    "Macro-categorias",
    options=all_macros,
    default=all_macros,
)
min_score = st.sidebar.slider("Score mínimo (confiança YAMNet)", 0.0, 1.0, 0.25, 0.05)

df = df[(df["macro_category"].isin(selected_macros)) & (df["score"] >= min_score)]

if df.empty:
    st.info("Nenhum evento atende aos filtros de categoria e score.")
    st.stop()

# --- Abas Principais ---
tab_ludic, tab_analytics = st.tabs(["🎬 Palco Sonoro (Lúdico)", "📊 Análise Técnica"])

# ========================
# ABA 1: PALCO SONORO LÚDICO
# ========================
with tab_ludic:
    available_ids = df["session_id"].unique().tolist()
    ludic_sessions = filtered_sessions[filtered_sessions["id"].isin(available_ids)]

    ludic_map = {
        f"#{row.id} — {row.session_name} ({row.location_name} | {row.started_at[:16]})": row.id
        for row in ludic_sessions.itertuples()
    }
    chosen_label = st.selectbox(
        "Escolha a sessão para assistir em circulação:",
        options=list(ludic_map.keys()),
    )
    chosen_id = ludic_map[chosen_label]

    session_meta = ludic_sessions[ludic_sessions["id"] == chosen_id].iloc[0].to_dict()
    session_events = df[df["session_id"] == chosen_id]
    frames = build_frames(session_events)

    if frames:
        render_ludic_player(session_meta, frames)
    else:
        st.info("Sem amostragens suficientes para reproduzir esta sessão.")

    st.divider()
    st.subheader("🕰️ Relógio Acústico 24h")
    st.caption("Som predominante e volume de detecções em cada hora do dia (conforme os filtros laterais)")
    render_24h_clock(df)    

# ========================
# ABA 2: ANÁLISE TÉCNICA
# ========================
with tab_analytics:
    df["minute_bucket"] = (
        df["date_local"]
        + " "
        + df["hour_local"].astype(str).str.zfill(2)
        + ":"
        + df["minute_local"].astype(str).str.zfill(2)
    )

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Sessões selecionadas", f"{df['session_id'].nunique()}")
    kpi2.metric("Detecções registradas", f"{len(df):,}".replace(",", "."))
    kpi3.metric("Categoria predominante", df["macro_category"].value_counts().idxmax())
    kpi4.metric("Nível médio (dBFS)", f"{df['rms_db'].mean():.1f} dB")

    st.divider()
    st.subheader("Linha do tempo minuto a minuto")

    timeline_df = (
        df.groupby(["minute_bucket", "macro_category"], as_index=False)
        .agg(ocorrencias=("id", "count"), db_medio=("rms_db", "mean"))
    )

    fig_timeline = px.bar(
        timeline_df,
        x="minute_bucket",
        y="ocorrencias",
        color="macro_category",
        color_discrete_map=MACRO_COLOR_MAP,
        hover_data={"db_medio": ":.1f"},
        labels={
            "minute_bucket": "Data / Minuto",
            "ocorrencias": "Detecções no minuto",
            "macro_category": "Macro-categoria",
        },
    )
    fig_timeline.update_layout(
        **PLOTLY_DARK_LAYOUT,
        barmode="stack",
        xaxis_tickangle=-35,
        height=400,
    )
    fig_timeline.update_xaxes(gridcolor="#1e293b")
    fig_timeline.update_yaxes(gridcolor="#1e293b")
    st.plotly_chart(fig_timeline, use_container_width=True)

    col_heat, col_rank = st.columns([3, 2])

    with col_heat:
        st.subheader("Mapa de calor por hora do dia")
        heat_df = (
            df.groupby(["macro_category", "hour_local"], as_index=False)["id"]
            .count()
            .rename(columns={"id": "ocorrencias"})
        )
        pivot_heat = (
            heat_df.pivot(index="macro_category", columns="hour_local", values="ocorrencias")
            .reindex(columns=range(24), fill_value=0)
            .fillna(0)
        )

        fig_heat = px.imshow(
            pivot_heat,
            labels={"x": "Hora do dia (0–23h)", "y": "Macro-categoria", "color": "Detecções"},
            aspect="auto",
            color_continuous_scale=[[0.0, "#0f172a"], [0.35, "#0369a1"], [0.7, "#f59e0b"], [1.0, "#ef4444"]],
        )
        fig_heat.update_layout(**PLOTLY_DARK_LAYOUT, height=380)
        fig_heat.update_xaxes(dtick=1, gridcolor="#1e293b")
        fig_heat.update_yaxes(gridcolor="#1e293b")
        st.plotly_chart(fig_heat, use_container_width=True)

    with col_rank:
        st.subheader("Ranking de macro-categorias")
        rank_df = (
            df.groupby("macro_category", as_index=False)
            .agg(
                ocorrencias=("id", "count"),
                score_medio=("score", "mean"),
                db_medio=("rms_db", "mean"),
            )
            .sort_values("ocorrencias", ascending=True)
        )

        fig_rank = px.bar(
            rank_df,
            x="ocorrencias",
            y="macro_category",
            color="macro_category",
            color_discrete_map=MACRO_COLOR_MAP,
            orientation="h",
            text="ocorrencias",
            hover_data={"score_medio": ":.2f", "db_medio": ":.1f"},
            labels={
                "ocorrencias": "Total de detecções",
                "macro_category": "Macro-categoria",
            },
        )
        fig_rank.update_layout(**PLOTLY_DARK_LAYOUT, height=380, showlegend=False)
        fig_rank.update_xaxes(gridcolor="#1e293b")
        fig_rank.update_yaxes(gridcolor="#1e293b")
        st.plotly_chart(fig_rank, use_container_width=True)

    st.divider()

    sub_raw, sub_sessions = st.tabs(["Top classes YAMNet (detalhado)", "Histórico de Sessões"])

    with sub_raw:
        raw_rank = (
            df.groupby(["macro_category", "raw_category"], as_index=False)
            .agg(
                ocorrencias=("id", "count"),
                score_medio=("score", "mean"),
                pico_db=("rms_db", "max"),
            )
            .sort_values("ocorrencias", ascending=False)
        )
        raw_rank.insert(
            0,
            "icone",
            [
                get_sound_visual(r.raw_category, r.macro_category)[0]
                for r in raw_rank.itertuples()
            ],
        )
        raw_rank["rotulo"] = [
            get_sound_visual(r.raw_category, r.macro_category)[1]
            for r in raw_rank.itertuples()
        ]

    st.dataframe(raw_rank, use_container_width=True, hide_index=True)

    with sub_sessions:
        st.dataframe(
            filtered_sessions[
                [
                    "id",
                    "session_name",
                    "location_name",
                    "neighborhood",
                    "environment_type",
                    "mic_position",
                    "weather",
                    "started_at",
                    "ended_at",
                    "status",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )