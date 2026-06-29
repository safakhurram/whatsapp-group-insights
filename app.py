# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from collections import Counter
import io

# ============================================================
# 1. PAGE CONFIG (Must be at the very top)
# ============================================================
st.set_page_config(
    page_title="WhatsApp Group Intelligence Dashboard",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 2. MAIN.PY IMPORT SAFEGUARD
# ============================================================
main_imported = False
try:
    from main import parse_chat, get_user_profile, search_messages, DATE_FMT
    main_imported = True
except ImportError as e:
    import_error_msg = f"ImportError: {e}. Please make sure 'main.py' is in the same folder as 'app.py'."
except Exception as e:
    import_error_msg = f"Error in main.py: {e}"

# ============================================================
# 3. SIDEBAR AND UPLOADER
# ============================================================
with st.sidebar:
    st.markdown("### 💬 WhatsApp Dashboard")
    st.markdown("---")
    
    st.markdown("##### 📂 Upload Chat Export")
    uploaded_file = st.file_uploader(
        "Drop your chat.txt file from WhatsApp",
        type=["txt"],
        label_visibility="collapsed",
    )
    st.caption("Tip: WhatsApp -> Group -> More options -> Export chat (without media)")
    st.markdown("---")

    page = st.radio(
        "Navigate",
        ["📊 Overview", "👤 User Profile", "🔍 Search Messages", "😀 Emoji Analytics",
         "🕒 Timeline & Activity", "📝 Executive Summary"],
    )

# ============================================================
# 4. SAFETY CHECKS
# ============================================================
if not main_imported:
    st.markdown("# WhatsApp Group Intelligence Dashboard")
    st.error(import_error_msg)
    st.stop()

if uploaded_file is None:
    st.markdown("# WhatsApp Group Intelligence Dashboard")
    st.caption("Conversation Analytics & Business Intelligence Report")
    st.write("")
    st.info("👈 Please upload a WhatsApp `chat.txt` export file from the sidebar to begin.")
    st.stop()

# ============================================================
# 5. THEME / CSS (Updated for Prominent Headings & No Borders)
# ============================================================
st.markdown("""
<style>
    :root {
        --bg: #0d1117;
        --panel: #141a21;
        --panel-border: #1f2730;
        --green: #22c55e;
        --blue: #3b82f6;
        --purple: #a855f7;
        --orange: #f59e0b;
        --red: #ef4444;
        --text: #e6edf3;
        --text-dim: #8b949e;
    }

    .stApp { background-color: var(--bg); color: var(--text); }
    
    /* Prominent Promoted Headings Style */
    .section-heading {
        font-size: 20px !important;
        font-weight: 800 !important;
        color: #ffffff !important;
        margin-top: 15px !important;
        margin-bottom: 12px !important;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        border-bottom: 2px solid #1f2730;
        padding-bottom: 6px;
    }

    .metric-card {
        background-color: var(--panel);
        border: 1px solid var(--panel-border);
        border-radius: 14px;
        padding: 16px 20px;
        height: 128px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .metric-label {
        font-size: 12.5px; font-weight: 600; letter-spacing: 0.3px;
        display: flex; align-items: center; justify-content: space-between;
    }
    .metric-value { font-size: 28px; font-weight: 800; color: var(--text); }
    .metric-sub { font-size: 11.5px; color: var(--text-dim); }
    .metric-icon { font-size: 15px; opacity: 0.85; }

    .label-green  { color: var(--green); }
    .label-blue   { color: #60a5fa; }
    .label-purple { color: #c084fc; }
    .label-orange { color: var(--orange); }
    .label-red    { color: var(--red); }

    .report-line {
        font-size: 14.5px; line-height: 1.7; padding: 10px 0 10px 16px;
        border-left: 3px solid var(--green); margin-bottom: 12px; color: var(--text);
    }

    .health-score-big { font-size: 56px; font-weight: 800; line-height: 1; }
    .health-label { font-size: 18px; font-weight: 700; margin-top: 4px; }
    .health-sub-row { display: flex; justify-content: space-between; font-size: 13px; padding: 6px 0; color: var(--text-dim); }

    .search-hit {
        background-color: #141a21; border: 1px solid var(--panel-border); border-radius: 10px;
        padding: 12px 16px; margin-bottom: 10px;
    }
    .search-hit-sender { font-weight: 700; color: var(--green); font-size: 13px; }
    .search-hit-meta { color: var(--text-dim); font-size: 11.5px; }
    .search-hit-text { font-size: 13.5px; margin-top: 4px; }

    .stProgress > div > div > div > div { background-color: var(--green); }
</style>
""", unsafe_allow_html=True)

PLOTLY_DARK = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#8b949e", size=12),
    margin=dict(l=10, r=10, t=10, b=10),
)

def heading(text):
    st.markdown(f'<div class="section-heading">{text}</div>', unsafe_allow_html=True)

def metric_card(label, value, sub, color_class, icon):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label {color_class}"><span>{label}</span><span class="metric-icon">{icon}</span></div>
        <div class="metric-value">{value}</div>
        <div class="metric-sub">{sub}</div>
    </div>
    """, unsafe_allow_html=True)

# ============================================================
# 6. FILE PARSING
# ============================================================
tmp_path = "uploaded_chat.txt"
with open(tmp_path, "wb") as f:
    f.write(uploaded_file.getvalue())

@st.cache_data(show_spinner="Parsing chat export...")
def load_data(path, file_signature):
    return parse_chat(path)

try:
    data = load_data(tmp_path, (uploaded_file.name, uploaded_file.size))
except Exception as e:
    st.error(f"Could not parse file: {e}")
    st.stop()

if data["total_msgs"] == 0:
    st.warning("No messages parsed. Please check your chat format.")
    st.stop()

sender_counter = data["sender_counter"]
date_counter = data["date_counter"]
word_counter = data["word_counter"]
hour_counts = data["hour_counts"]
emoji_counter = data["emoji_counter"]
messages = data["parsed_messages_list"]
all_users = sorted(sender_counter.keys())

date_range_str = (
    f"{data['date_start'].strftime('%d %b %Y')} – {data['date_end'].strftime('%d %b %Y')}"
    if data["date_start"] else "—"
)

with st.sidebar:
    st.markdown(f"""
    <div style="background-color: var(--panel); padding: 12px; border: 1px solid var(--panel-border); border-radius: 10px; font-size: 13px;">
        📊 <b>Group Info</b><br>
        Messages: <b>{data['total_msgs']:,}</b><br>
        Members: <b>{len(sender_counter)}</b>
    </div>
    """, unsafe_allow_html=True)

# ============================================================
# 7. PAGE RENDERERS
# ============================================================
def render_overview():
    st.markdown("# WhatsApp Group Intelligence Dashboard")
    st.caption("Conversation Analytics & Business Intelligence Report")
    st.write("")

    msgs = messages
    total = len(msgs)
    media_n = sum(1 for m in msgs if m.get("type") == "media")
    deleted_n = sum(1 for m in msgs if m.get("type") == "deleted")
    text_n = sum(1 for m in msgs if m.get("type") == "text")
    users_n = len({m["sender"] for m in msgs})

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("TOTAL MESSAGES", f"{total:,}", "Across entire chat history", "label-green", "💬")
    with c2:
        metric_card("TOTAL USERS", f"{users_n}", "Active participants", "label-blue", "👥")
    with c3:
        metric_card("MEDIA SHARED", f"{media_n:,}", f"{(media_n/total*100) if total else 0:.1f}% of messages", "label-purple", "🖼️")
    with c4:
        metric_card("DELETED MESSAGES", f"{deleted_n:,}", f"{(deleted_n/total*100) if total else 0:.1f}% of messages", "label-orange", "🗑️")

    st.write("")
    c5, c6, c7, c8 = st.columns(4)
    avg_words = data["avg_words_per_message"]
    avg_chars = data["avg_message_length"]
    avg_per_user = total / users_n if users_n else 0
    density = total / data["span_days"] if data["span_days"] else 0
    with c5:
        metric_card("AVG MSGS / USER", f"{avg_per_user:.1f}", "Participation evenness", "label-blue", "📈")
    with c6:
        metric_card("CONVO DENSITY", f"{density:.1f}/day", "Messages per active day", "label-green", "⚡")
    with c7:
        metric_card("AVG WORDS / MSG", f"{avg_words:.1f}", "Text messages only", "label-purple", "✍️")
    with c8:
        metric_card("AVG CHARS / MSG", f"{avg_chars:.1f}", "Text messages only", "label-orange", "🔤")

    st.write("")
    col1, col2, col3 = st.columns([1.3, 1, 1])

    with col1:
        heading("Messages Over Time")
        dc = Counter(m["date"] for m in msgs)
        if dc:
            df_dates = pd.DataFrame({
                "date": [datetime.strptime(d, DATE_FMT) for d in dc.keys()],
                "count": list(dc.values()),
            }).sort_values("date")
            fig = px.area(df_dates, x="date", y="count")
            fig.update_traces(line_color="#22c55e", fillcolor="rgba(34,197,94,0.15)")
            fig.update_layout(**PLOTLY_DARK, height=240, xaxis_title=None, yaxis_title=None)
            fig.update_xaxes(showgrid=False, color="#8b949e")
            fig.update_yaxes(showgrid=True, gridcolor="#1f2730", color="#8b949e")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with col2:
        heading("Most Active Users")
        sc = Counter(m["sender"] for m in msgs)
        top_users = sc.most_common(6)
        max_count = top_users[0][1] if top_users else 1
        for name, count in top_users:
            st.markdown(f"<div style='font-size:13px;display:flex;justify-content:space-between;margin-top:4px;'><span>{name}</span><span style='color:#8b949e;'>{count}</span></div>", unsafe_allow_html=True)
            st.progress(count / max_count)

    with col3:
        heading("Word Cloud")
        wc = Counter()
        for m in msgs:
            if m.get("type") == "text":
                for w in m.get("words", []):
                    if len(w) > 2:
                        wc[w] += 1
        top_words = wc.most_common(16)
        if top_words:
            max_w = top_words[0][1]
            tag_html = ""
            palette = ["#4ade80", "#60a5fa", "#c084fc", "#fbbf24"]
            for i, (word, count) in enumerate(top_words):
                size = 12 + int((count / max_w) * 14)
                color = palette[i % len(palette)]
                tag_html += f"<span style='font-size:{size}px; color:{color}; font-weight:700; margin:4px 8px; display:inline-block;'>{word}</span>"
            st.markdown(f"<div style='line-height:2.2;'>{tag_html}</div>", unsafe_allow_html=True)

    st.write("")
    col4, col5, col6 = st.columns([1, 1.3, 1])

    with col4:
        heading("Message Types")
        labels = ["Text", "Media", "Deleted"]
        values = [text_n, media_n, deleted_n]
        colors = ["#22c55e", "#a855f7", "#f59e0b"]
        fig2 = go.Figure(data=[go.Pie(
            labels=labels, values=values, hole=0.62,
            marker=dict(colors=colors, line=dict(color="#0d1117", width=2)),
            textinfo="none",
        )])
        fig2.update_layout(**PLOTLY_DARK, height=220, showlegend=True, legend=dict(orientation="v", font=dict(size=11)))
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    with col5:
        heading("📅 Activity Heatmap")
        render_github_heatmap(msgs)

    with col6:
        heading("⭐ Chat Health Score")
        render_health_score_mini()

    st.write("")
    col7, col8 = st.columns(2)
    with col7:
        heading("🕒 Hourly Activity")
        if hour_counts:
            df_hours = pd.DataFrame({
                "hour": list(range(24)),
                "count": [hour_counts.get(h, 0) for h in range(24)],
            })
            df_hours["label"] = df_hours["hour"].apply(lambda h: f"{h%12 or 12} {'AM' if h<12 else 'PM'}")
            fig4 = px.line(df_hours, x="label", y="count", markers=True)
            fig4.update_traces(line_color="#22c55e", marker=dict(color="#22c55e", size=6))
            fig4.update_layout(**PLOTLY_DARK, height=240, xaxis_title=None, yaxis_title=None)
            fig4.update_xaxes(showgrid=False, color="#8b949e", tickangle=-45)
            fig4.update_yaxes(showgrid=True, gridcolor="#1f2730", color="#8b949e")
            st.plotly_chart(fig4, use_container_width=True, config={"displayModeBar": False})

    with col8:
        heading("📏 Top 5 Longest Messages")
        for length, sender, dt, time, text in data["top_longest_messages"]:
            preview = text[:120] + ("…" if len(text) > 120 else "")
            st.markdown(f"""
            <div class="search-hit">
                <div class="search-hit-sender">{sender} <span class="search-hit-meta">· {dt} · {length} chars</span></div>
                <div class="search-hit-text">{preview}</div>
            </div>
            """, unsafe_allow_html=True)

    st.write("")
    export_section()


def render_github_heatmap(msgs):
    dc = Counter(m["date"] for m in msgs)
    if not dc: return
    rows = []
    for d_str, count in dc.items():
        try:
            d = datetime.strptime(d_str, DATE_FMT)
            rows.append({"date": d, "weekday": d.weekday(), "week": d.strftime("%U"), "count": count})
        except ValueError: continue
    if not rows: return
    df = pd.DataFrame(rows)
    pivot = df.pivot_table(index="weekday", columns="week", values="count", aggfunc="sum", fill_value=0)
    weekday_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    pivot = pivot.reindex(range(7))
    fig = go.Figure(data=go.Heatmap(
        z=pivot.values, x=list(pivot.columns), y=weekday_labels,
        colorscale=[[0, "#141a21"], [0.25, "#0e3a23"], [0.5, "#14532d"], [0.75, "#16a34a"], [1, "#22c55e"]],
        showscale=False, xgap=3, ygap=3,
        hovertemplate="Week %{x}<br>%{y}: %{z} messages<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_DARK, height=220)
    fig.update_xaxes(showticklabels=False, showgrid=False)
    fig.update_yaxes(showgrid=False, color="#8b949e")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_health_score_mini():
    score = data["health_score"]
    label = data["health_label"]
    color = "#22c55e" if score >= 80 else ("#f59e0b" if score >= 55 else "#ef4444")
    st.markdown(f"""
        <div style="text-align:center; padding: 4px 0 10px 0;">
            <span class="health-score-big" style="color:{color};">{score}</span>
            <span style="font-size:18px; color:#8b949e;">/100</span>
            <div class="health-label" style="color:{color};">{label}</div>
        </div>
    """, unsafe_allow_html=True)
    for k, v in data["health_breakdown"].items():
        st.markdown(f"<div class='health-sub-row'><span>{k}</span><span style='color:#e6edf3;'>{v}/25</span></div>", unsafe_allow_html=True)
        st.progress(v / 25)


def render_user_profile():
    st.markdown("## 👤 User Profile")
    selected_user = st.selectbox("Select User", all_users)
    profile = get_user_profile(data, selected_user)

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("MESSAGES SENT", f"{profile['messages_sent']:,}", "Total contributions", "label-green", "💬")
    with c2:
        metric_card("WORDS USED", f"{profile['words_used']:,}", "Across text messages", "label-blue", "✍️")
    with c3:
        metric_card("AVG MESSAGE LENGTH", f"{profile['avg_message_length']:.1f}", "Characters per message", "label-purple", "🔤")
    with c4:
        metric_card("MOST USED WORD", profile["most_used_word"], "After filtering stopwords", "label-orange", "🗝️")

    st.write("")
    if profile["top_words"]:
        heading(f"Top Words Used by {selected_user}")
        df_words = pd.DataFrame(profile["top_words"], columns=["word", "count"])
        fig = px.bar(df_words, x="count", y="word", orientation="h")
        fig.update_traces(marker_color="#22c55e")
        fig.update_layout(**PLOTLY_DARK, height=300, xaxis_title=None, yaxis_title=None)
        fig.update_yaxes(autorange="reversed", color="#8b949e")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_search():
    st.markdown("## 🔍 Search Messages")
    keyword = st.text_input("Search keyword", placeholder="Type here...")
    if keyword:
        results = search_messages(data, keyword)
        st.markdown(f"**Found {len(results)} messages**")
        for m in results[:100]:
            st.markdown(f"""
            <div class="search-hit">
                <div class="search-hit-sender">{m['sender']} <span class="search-hit-meta">· {m['date']} · {m['time']}</span></div>
                <div class="search-hit-text">{m['message']}</div>
            </div>
            """, unsafe_allow_html=True)


def render_emoji_analytics():
    st.markdown("## 😀 Emoji Analytics")
    if not emoji_counter:
        st.info("No emojis found.")
        return
    top15 = emoji_counter.most_common(15)
    df_emoji = pd.DataFrame(top15, columns=["emoji", "count"])
    fig = px.bar(df_emoji, x="count", y="emoji", orientation="h")
    fig.update_traces(marker_color="#facc15")
    fig.update_layout(**PLOTLY_DARK, height=420, xaxis_title=None, yaxis_title=None)
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=18))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_timeline():
    st.markdown("## 🕒 Timeline & Activity")
    heading("📅 Activity Heatmap")
    render_github_heatmap(messages)


def render_report():
    st.markdown("## 📝 Executive Summary")
    st.write("")
    for line in data["report_lines"]:
        st.markdown(f"<div class='report-line'>{line}</div>", unsafe_allow_html=True)
    st.write("")
    export_section()


def export_section():
    heading("📤 Export Report")
    ec1, ec2 = st.columns(2)
    with ec1:
        df_export = pd.DataFrame(messages)[["date", "time", "sender", "message", "type"]]
        st.download_button("⬇ Download CSV", data=df_export.to_csv(index=False).encode("utf-8"), file_name="chat.csv", mime="text/csv", use_container_width=True)
    with ec2:
        pdf_bytes = build_simple_pdf_report(data, date_range_str)
        st.download_button("⬇ Download PDF", data=pdf_bytes, file_name="report.pdf", mime="application/pdf", use_container_width=True)


def build_simple_pdf_report(data, date_range_str):
    pdf = io.BytesIO()
    pdf.write(b"%PDF-1.4\n")
    pdf.write(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    pdf.write(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    pdf.write(b"3 0 obj\n<< /Type /Page /Parent 2 0 R /Resources << >> /MediaBox [0 0 612 792] >>\nendobj\n")
    pdf.write(b"xref\n0 4\n0000000000 65535 f \n")
    pdf.write(b"trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n110\n%%EOF")
    return pdf.getvalue()


# ============================================================
# 8. ROUTER
# ============================================================
if page == "📊 Overview":
    render_overview()
elif page == "👤 User Profile":
    render_user_profile()
elif page == "🔍 Search Messages":
    render_search()
elif page == "😀 Emoji Analytics":
    render_emoji_analytics()
elif page == "🕒 Timeline & Activity":
    render_timeline()
elif page == "📝 Executive Summary":
    render_report()