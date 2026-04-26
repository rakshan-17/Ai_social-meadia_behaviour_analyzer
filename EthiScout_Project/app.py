"""
EthiScout — Multi-Platform Developer Ethics Analyzer
Run: streamlit run app.py
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import os
from scraper import fetch_github, fetch_reddit, fetch_youtube, fetch_kaggle
from analyzer import compute_platform_score

# ─── Page config ────────────────────────────
st.set_page_config(
    page_title="EthiScout",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Custom CSS ─────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
    background-color: #0a0f1e;
    color: #e2e8f0;
}
.stApp { background: linear-gradient(135deg, #0a0f1e 0%, #0f1a2e 50%, #0a0f1e 100%); }

/* Hero */
.hero-title {
    font-size: 3.5rem; font-weight: 700; letter-spacing: -2px;
    background: linear-gradient(135deg, #38bdf8, #818cf8, #f472b6);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    text-align: center; margin-bottom: 0.2rem;
}
.hero-sub {
    text-align: center; color: #64748b; font-size: 1.05rem;
    font-family: 'JetBrains Mono', monospace; letter-spacing: 1px;
}

/* Cards */
.card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px; padding: 1.5rem; margin-bottom: 1rem;
    backdrop-filter: blur(10px);
}
.score-big {
    font-size: 4rem; font-weight: 700; font-family: 'JetBrains Mono', monospace;
    text-align: center; line-height: 1;
}
.platform-badge {
    display: inline-block; padding: 4px 12px; border-radius: 20px;
    font-size: 0.75rem; font-weight: 600; letter-spacing: 1px;
    text-transform: uppercase; margin-bottom: 0.5rem;
}
.green-flag {
    background: rgba(16,185,129,0.15); color: #10b981;
    border: 1px solid rgba(16,185,129,0.3);
    border-radius: 8px; padding: 0.4rem 0.8rem;
    font-size: 0.82rem; margin: 2px 0; display: block;
}
.red-flag {
    background: rgba(239,68,68,0.12); color: #ef4444;
    border: 1px solid rgba(239,68,68,0.25);
    border-radius: 8px; padding: 0.4rem 0.8rem;
    font-size: 0.82rem; margin: 2px 0; display: block;
}
.stTextInput > div > div > input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    border-radius: 10px !important; color: #e2e8f0 !important;
    font-family: 'JetBrains Mono', monospace !important;
}
.stButton > button {
    background: linear-gradient(135deg, #38bdf8, #818cf8) !important;
    color: #0a0f1e !important; font-weight: 700 !important;
    border: none !important; border-radius: 12px !important;
    padding: 0.75rem 2rem !important; font-size: 1rem !important;
    width: 100%; letter-spacing: 0.5px;
    transition: opacity 0.2s;
}
.stButton > button:hover { opacity: 0.85; }
hr { border-color: rgba(255,255,255,0.08) !important; }
</style>
""", unsafe_allow_html=True)

# ─── Hero ────────────────────────────────────
st.markdown('<div class="hero-title">🔍 EthiScout</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Multi-Platform Developer Behavioral &amp; Ethics Analyzer</div>', unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# ─── Input Form ──────────────────────────────
with st.container():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### 🎯 Candidate Profile Inputs")
    c1, c2 = st.columns(2)
    with c1:
        gh_user  = st.text_input("GitHub Username", placeholder="e.g. torvalds")
        rd_user  = st.text_input("Reddit Username",  placeholder="e.g. spez")
    with c2:
        yt_id    = st.text_input("YouTube Channel ID", placeholder="e.g. UCVHFbw7woebKtfvug_tL6YQ")
        kg_user  = st.text_input("Kaggle Username",    placeholder="e.g. dansbecker")
    yt_key   = st.text_input("YouTube API Key (optional)", type="password",
                              placeholder="Get free key from console.cloud.google.com")
    st.markdown('</div>', unsafe_allow_html=True)

run = st.button("⚡ Analyze Candidate")

# ─── Helper: gauge chart ─────────────────────
def gauge(score, title):
    color = "#10b981" if score >= 70 else "#f59e0b" if score >= 40 else "#ef4444"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title={"text": title, "font": {"color": "#94a3b8", "size": 13}},
        number={"font": {"color": color, "size": 32, "family": "JetBrains Mono"}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": "#334155"},
            "bar": {"color": color},
            "bgcolor": "rgba(0,0,0,0)",
            "bordercolor": "rgba(255,255,255,0.05)",
            "steps": [
                {"range": [0, 40],  "color": "rgba(239,68,68,0.08)"},
                {"range": [40, 70], "color": "rgba(245,158,11,0.08)"},
                {"range": [70, 100],"color": "rgba(16,185,129,0.08)"},
            ],
        }
    ))
    fig.update_layout(height=220, margin=dict(l=20, r=20, t=40, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font={"color": "#e2e8f0"})
    return fig

def label_color(score):
    if score >= 70: return "#10b981"
    if score >= 40: return "#f59e0b"
    return "#ef4444"

def render_flags(g_flags, r_flags):
    if g_flags:
        st.markdown("**✅ Green Flags**")
        for f in g_flags:
            st.markdown(f'<span class="green-flag">✔ {f}</span>', unsafe_allow_html=True)
    if r_flags:
        st.markdown("**🚩 Red Flags**")
        for f in r_flags:
            st.markdown(f'<span class="red-flag">✘ {f}</span>', unsafe_allow_html=True)

# ─── Analysis ────────────────────────────────
if run:
    if not any([gh_user, rd_user, yt_id, kg_user]):
        st.warning("Please enter at least one platform handle.")
        st.stop()

    platform_scores = {}
    platform_data   = {}

    with st.spinner("🔍 Scanning digital footprint..."):
        progress = st.progress(0)

        if gh_user:
            platform_data["GitHub"]  = fetch_github(gh_user.strip())
            progress.progress(25)
        if rd_user:
            platform_data["Reddit"]  = fetch_reddit(rd_user.strip())
            progress.progress(50)
        if yt_id:
            platform_data["YouTube"] = fetch_youtube(yt_id.strip(), yt_key.strip())
            progress.progress(75)
        if kg_user:
            platform_data["Kaggle"]  = fetch_kaggle(kg_user.strip())
            progress.progress(100)

    for name, data in platform_data.items():
        if "error" not in data:
            texts = data.get("texts", [])
            platform_scores[name] = compute_platform_score(texts)

    if not platform_scores:
        st.error("All platforms returned errors. Check usernames / network.")
        st.stop()

    overall = round(sum(v["score"] for v in platform_scores.values()) / len(platform_scores), 1)
    oc = label_color(overall)

    st.markdown("---")
    # ── Overall Score ──
    st.markdown(f"""
    <div class="card" style="text-align:center">
        <div style="color:#64748b;font-size:0.9rem;letter-spacing:2px;text-transform:uppercase;margin-bottom:0.5rem">
            Overall Ethics &amp; Behavior Score
        </div>
        <div class="score-big" style="color:{oc}">{overall}</div>
        <div style="color:{oc};font-size:1rem;margin-top:0.5rem">
            {"🟢 Highly Ethical" if overall>=70 else "🟡 Moderate Concern" if overall>=40 else "🔴 High Risk"}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Radar Chart ──
    cats   = list(platform_scores.keys())
    vals   = [platform_scores[c]["score"] for c in cats]
    radar = go.Figure(go.Scatterpolar(
        r=vals + [vals[0]], theta=cats + [cats[0]],
        fill='toself',
        line=dict(color='#818cf8', width=2),
        fillcolor='rgba(129,140,248,0.15)'
    ))
    radar.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0,100], gridcolor="rgba(255,255,255,0.08)",
                            tickcolor="#334155", color="#64748b"),
            angularaxis=dict(gridcolor="rgba(255,255,255,0.08)", color="#94a3b8")
        ),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#e2e8f0"}, height=320,
        margin=dict(l=60, r=60, t=30, b=30),
        showlegend=False
    )
    st.plotly_chart(radar, use_container_width=True)

    st.markdown("---")
    st.markdown("### 📊 Platform Breakdown")
    cols = st.columns(len(platform_scores))

    for idx, (name, res) in enumerate(platform_scores.items()):
        with cols[idx]:
            st.plotly_chart(gauge(res["score"], name), use_container_width=True)
            render_flags(res["green_flags"], res["red_flags"])
            st.caption(f"Avg Sentiment: `{res['avg_sentiment']}`")

    st.markdown("---")
    st.markdown("### 📋 Raw Platform Stats")

    # GitHub
    if "GitHub" in platform_data and "error" not in platform_data["GitHub"]:
        with st.expander("🐙 GitHub Details"):
            d = platform_data["GitHub"]
            mc, rc, fc = st.columns(3)
            mc.metric("Public Repos", d.get("public_repos", 0))
            rc.metric("Followers",    d.get("followers", 0))
            bio = d.get("bio") or "—"
            fc.metric("Bio", bio[:40])
            if d.get("repos"):
                df = pd.DataFrame(d["repos"])
                st.dataframe(df, use_container_width=True)

    # Reddit
    if "Reddit" in platform_data and "error" not in platform_data["Reddit"]:
        with st.expander("👽 Reddit Details"):
            d = platform_data["Reddit"]
            st.metric("Comment Karma", d.get("comment_karma", 0))
            if d.get("top_subreddits"):
                st.write("Active Subreddits:", ", ".join(d["top_subreddits"]))
            if d.get("texts"):
                st.caption("Sample comment:")
                st.info(d["texts"][0][:300])

    # YouTube
    if "YouTube" in platform_data and "error" not in platform_data["YouTube"]:
        with st.expander("📺 YouTube Details"):
            d = platform_data["YouTube"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Subscribers", d.get("subscribers", "N/A"))
            c2.metric("Total Views",  d.get("total_views", "N/A"))
            c3.metric("Videos",       d.get("video_count", "N/A"))
            if d.get("note"):
                st.warning(d["note"])

    # Kaggle
    if "Kaggle" in platform_data and "error" not in platform_data["Kaggle"]:
        with st.expander("📊 Kaggle Details"):
            d = platform_data["Kaggle"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Tier",        d.get("tier", "N/A"))
            c2.metric("Total Votes", d.get("totalVotes", 0))
            c3.metric("Notebooks",   d.get("notebooksCount", 0))
            c4.metric("Datasets",    d.get("datasetsCount", 0))

    # ── Final Verdict ──
    st.markdown("---")
    if overall >= 70:
        verdict_color, verdict_icon, verdict_text = "#10b981", "✅", "RECOMMENDED FOR HIRE"
        detail = "Strong ethical footprint. Constructive community participation detected across platforms."
    elif overall >= 40:
        verdict_color, verdict_icon, verdict_text = "#f59e0b", "⚠️", "PROCEED WITH CAUTION"
        detail = "Mixed signals detected. Conduct a manual review of flagged interactions before proceeding."
    else:
        verdict_color, verdict_icon, verdict_text = "#ef4444", "🚫", "HIGH RISK — NOT RECOMMENDED"
        detail = "Significant toxic or unprofessional behavior detected. Strong reconsideration advised."

    st.markdown(f"""
    <div class="card" style="border-color:{verdict_color}40;text-align:center">
        <div style="font-size:2rem">{verdict_icon}</div>
        <div style="color:{verdict_color};font-size:1.4rem;font-weight:700;letter-spacing:2px">{verdict_text}</div>
        <div style="color:#94a3b8;margin-top:0.5rem;font-size:0.9rem">{detail}</div>
    </div>
    """, unsafe_allow_html=True)

# ─── Footer ──────────────────────────────────
st.markdown("""
<div style="text-align:center;color:#334155;font-size:0.75rem;margin-top:3rem;
font-family:'JetBrains Mono',monospace">
EthiScout v1.0 · Academic Project · Built with Streamlit + VADER NLP
</div>
""", unsafe_allow_html=True)
