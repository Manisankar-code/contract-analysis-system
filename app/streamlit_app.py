"""
Streamlit Web UI for Contract Analysis System
Premium interactive interface for analyzing legal contracts end-to-end.
"""

import sys
import json
import logging
import tempfile
import time
from pathlib import Path
from typing import Optional, Dict, List

import streamlit as st
import pandas as pd

# ── path fix so src.* imports work when running directly ─────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.contract_pipeline import create_pipeline
from src.config import PipelineConfig, create_required_dirs
from src.utils.data_structures import EntityType, ClauseType, ExtractionResult

# ── logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Page configuration
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Contract Analysis System",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS – premium dark-glass aesthetic
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Google Font */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Dark gradient background */
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #1a1a3e 40%, #24243e 100%);
    color: #e8e8f0;
}

/* Top header */
.main-header {
    font-size: 2.6rem;
    font-weight: 700;
    background: linear-gradient(90deg, #a78bfa, #60a5fa, #34d399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-align: center;
    margin-bottom: 0.2rem;
    line-height: 1.2;
}
.sub-header {
    text-align: center;
    color: #94a3b8;
    font-size: 1.05rem;
    margin-bottom: 2rem;
}

/* Glass cards */
.glass-card {
    background: rgba(255,255,255,0.05);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 16px;
    padding: 1.5rem;
    margin: 0.8rem 0;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.glass-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 40px rgba(167,139,250,0.15);
}

/* Entity badge */
.entity-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    margin: 0.2rem;
    letter-spacing: 0.03em;
}
.entity-OBLIGOR    { background: rgba(167,139,250,0.25); color: #c4b5fd; border: 1px solid #7c3aed; }
.entity-LENDER     { background: rgba(96,165,250,0.25);  color: #93c5fd; border: 1px solid #2563eb; }
.entity-AMOUNT     { background: rgba(52,211,153,0.25);  color: #6ee7b7; border: 1px solid #059669; }
.entity-INTEREST_RATE { background: rgba(251,191,36,0.25); color: #fde68a; border: 1px solid #d97706; }
.entity-MATURITY_DATE { background: rgba(251,113,133,0.25); color: #fda4af; border: 1px solid #e11d48; }
.entity-EFFECTIVE_DATE { background: rgba(253,186,116,0.25); color: #fed7aa; border: 1px solid #ea580c; }
.entity-GOVERNING_LAW { background: rgba(165,243,252,0.25); color: #a5f3fc; border: 1px solid #0891b2; }

/* Clause type tag */
.clause-tag {
    display: inline-block;
    padding: 0.2rem 0.65rem;
    border-radius: 6px;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.clause-PAYMENT        { background: rgba(52,211,153,0.2);  color: #34d399; border-left: 3px solid #34d399; }
.clause-TERMINATION    { background: rgba(251,113,133,0.2); color: #fb7185; border-left: 3px solid #fb7185; }
.clause-CONFIDENTIALITY{ background: rgba(167,139,250,0.2); color: #a78bfa; border-left: 3px solid #a78bfa; }
.clause-LIABILITY      { background: rgba(251,191,36,0.2);  color: #fbbf24; border-left: 3px solid #fbbf24; }
.clause-INDEMNIFICATION{ background: rgba(96,165,250,0.2);  color: #60a5fa; border-left: 3px solid #60a5fa; }
.clause-WARRANTY       { background: rgba(253,186,116,0.2); color: #fdba74; border-left: 3px solid #fdba74; }
.clause-ASSIGNMENT     { background: rgba(165,243,252,0.2); color: #67e8f9; border-left: 3px solid #67e8f9; }
.clause-DISPUTE        { background: rgba(244,114,182,0.2); color: #f472b6; border-left: 3px solid #f472b6; }
.clause-OTHER          { background: rgba(148,163,184,0.2); color: #94a3b8; border-left: 3px solid #94a3b8; }

/* Metric cards */
.metric-box {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    text-align: center;
}
.metric-value {
    font-size: 2.5rem;
    font-weight: 700;
    line-height: 1;
    margin-bottom: 0.25rem;
}
.metric-label {
    font-size: 0.82rem;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}

/* Progress bars */
.conf-bar-bg {
    background: rgba(255,255,255,0.1);
    border-radius: 999px;
    height: 6px;
    width: 100%;
    overflow: hidden;
}
.conf-bar-fill {
    height: 6px;
    border-radius: 999px;
    background: linear-gradient(90deg, #a78bfa, #60a5fa);
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: rgba(15,12,41,0.95);
    border-right: 1px solid rgba(255,255,255,0.07);
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #7c3aed, #2563eb);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.7rem 1.5rem;
    font-weight: 600;
    font-size: 1rem;
    transition: all 0.2s ease;
    width: 100%;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 8px 25px rgba(124,58,237,0.4);
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: rgba(255,255,255,0.04);
    border: 2px dashed rgba(167,139,250,0.4);
    border-radius: 12px;
    padding: 1rem;
}

/* Text area */
.stTextArea textarea {
    background: rgba(255,255,255,0.05) !important;
    color: #e2e8f0 !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    border-radius: 10px !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 8px;
    padding: 0.5rem 1.5rem;
    color: #94a3b8;
    font-weight: 500;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #7c3aed33, #2563eb33);
    color: #a78bfa;
}

/* Hide Streamlit branding */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Session state helpers
# ─────────────────────────────────────────────────────────────────────────────

def _init_state():
    defaults = {
        "result": None,
        "analysis_time": 0.0,
        "source_text": "",
        "source_name": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline cache
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def load_pipeline():
    """Load analysis pipeline (cached across sessions)."""
    create_required_dirs()
    config = PipelineConfig()
    return create_pipeline(config)


# ─────────────────────────────────────────────────────────────────────────────
# UI helpers
# ─────────────────────────────────────────────────────────────────────────────

ENTITY_COLORS = {
    EntityType.OBLIGOR: "#a78bfa",
    EntityType.LENDER: "#60a5fa",
    EntityType.AMOUNT: "#34d399",
    EntityType.INTEREST_RATE: "#fbbf24",
    EntityType.MATURITY_DATE: "#fb7185",
    EntityType.EFFECTIVE_DATE: "#fdba74",
    EntityType.GOVERNING_LAW: "#67e8f9",
}

CLAUSE_EMOJIS = {
    ClauseType.PAYMENT: "💳",
    ClauseType.TERMINATION: "🔴",
    ClauseType.CONFIDENTIALITY: "🔒",
    ClauseType.LIABILITY: "⚖️",
    ClauseType.INDEMNIFICATION: "🛡️",
    ClauseType.WARRANTY: "✅",
    ClauseType.ASSIGNMENT: "🔄",
    ClauseType.DISPUTE: "⚔️",
    ClauseType.OTHER: "📄",
}


def _conf_bar(confidence: float) -> str:
    pct = int(confidence * 100)
    return (
        f'<div class="conf-bar-bg">'
        f'<div class="conf-bar-fill" style="width:{pct}%"></div>'
        f'</div>'
    )


def _conf_color(confidence: float) -> str:
    if confidence >= 0.85:
        return "#34d399"
    elif confidence >= 0.65:
        return "#fbbf24"
    else:
        return "#fb7185"


def render_entity_badge(entity_type: str, text: str) -> str:
    return (
        f'<span class="entity-badge entity-{entity_type}" '
        f'title="{entity_type}">{text}</span>'
    )


def render_clause_tag(clause_type: str) -> str:
    return f'<span class="clause-tag clause-{clause_type}">{clause_type}</span>'


def render_metric(value, label: str, color: str = "#a78bfa") -> str:
    return (
        f'<div class="metric-box">'
        f'<div class="metric-value" style="color:{color}">{value}</div>'
        f'<div class="metric-label">{label}</div>'
        f'</div>'
    )


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown("## ⚖️ Contract Analysis")
        st.markdown("---")

        # Input method
        input_method = st.radio(
            "📂 Input Method",
            ["Upload File", "Paste Text", "Sample Contracts"],
            index=0,
        )

        st.markdown("---")
        st.markdown("### ⚙️ Analysis Settings")

        entity_threshold = st.slider(
            "Entity Confidence Threshold",
            min_value=0.1, max_value=1.0, value=0.5, step=0.05,
            help="Minimum confidence score to include an entity",
        )
        clause_threshold = st.slider(
            "Clause Confidence Threshold",
            min_value=0.1, max_value=1.0, value=0.30, step=0.05,
            help="Minimum confidence score to include a clause",
        )

        st.markdown("---")
        st.markdown("### 🏷️ Entity Types")
        for et in EntityType:
            color = ENTITY_COLORS.get(et, "#94a3b8")
            st.markdown(
                f'<span style="color:{color}">●</span> {et.value}',
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.markdown("### 📋 Clause Types")
        for ct in ClauseType:
            emoji = CLAUSE_EMOJIS.get(ct, "📄")
            st.markdown(f"{emoji} {ct.value}")

    return input_method, entity_threshold, clause_threshold


# ─────────────────────────────────────────────────────────────────────────────
# Analysis trigger
# ─────────────────────────────────────────────────────────────────────────────

def run_analysis(text: str, pipeline, entity_threshold: float, clause_threshold: float) -> ExtractionResult:
    """Run the analysis pipeline and return the result."""
    t0 = time.time()
    result = pipeline.analyze_text(text)
    st.session_state["analysis_time"] = time.time() - t0
    return result


# ─────────────────────────────────────────────────────────────────────────────
# Result rendering
# ─────────────────────────────────────────────────────────────────────────────

def render_summary_row(result: ExtractionResult, entity_threshold: float, clause_threshold: float):
    """Top-level KPI row."""
    filtered_entities = [e for e in result.entities if e.confidence >= entity_threshold]
    filtered_clauses = [c for c in result.clauses if c.confidence >= clause_threshold]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            render_metric(len(filtered_entities), "Entities Found", "#a78bfa"),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            render_metric(len(filtered_clauses), "Clauses Classified", "#60a5fa"),
            unsafe_allow_html=True,
        )
    with c3:
        avg_conf = (
            sum(e.confidence for e in filtered_entities) / len(filtered_entities)
            if filtered_entities else 0
        )
        st.markdown(
            render_metric(f"{avg_conf:.0%}", "Avg Entity Conf.", "#34d399"),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            render_metric(
                f"{st.session_state.get('analysis_time', 0):.2f}s",
                "Analysis Time",
                "#fbbf24",
            ),
            unsafe_allow_html=True,
        )


def render_entities_tab(result: ExtractionResult, entity_threshold: float):
    """Render the Entities tab."""
    filtered = [e for e in result.entities if e.confidence >= entity_threshold]

    if not filtered:
        st.info("No entities found above the confidence threshold.")
        return

    # Group by type
    grouped: Dict[EntityType, list] = {}
    for e in filtered:
        grouped.setdefault(e.entity_type, []).append(e)

    for entity_type, entities in grouped.items():
        color = ENTITY_COLORS.get(entity_type, "#94a3b8")
        st.markdown(
            f'<div class="glass-card">'
            f'<h4 style="color:{color};margin:0 0 0.75rem 0;">'
            f'● {entity_type.value} ({len(entities)})</h4>',
            unsafe_allow_html=True,
        )
        for ent in entities:
            conf_pct = f"{ent.confidence:.0%}"
            conf_col = _conf_color(ent.confidence)
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:1rem;'
                f'padding:0.4rem 0;border-bottom:1px solid rgba(255,255,255,0.06);">'
                f'  <div style="flex:1;font-size:1.0rem;font-weight:500;">{ent.text}</div>'
                f'  <div style="min-width:120px;">{_conf_bar(ent.confidence)}</div>'
                f'  <div style="min-width:48px;text-align:right;font-size:0.85rem;'
                f'color:{conf_col};font-weight:600;">{conf_pct}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    # DataFrame export
    st.markdown("---")
    st.subheader("📊 Export Table")
    rows = [
        {
            "Type": e.entity_type.value,
            "Text": e.text,
            "Confidence": f"{e.confidence:.2%}",
            "Start": e.start,
            "End": e.end,
        }
        for e in filtered
    ]
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    csv = df.to_csv(index=False)
    st.download_button(
        "⬇️ Download Entities CSV",
        data=csv,
        file_name="entities.csv",
        mime="text/csv",
    )


def render_clauses_tab(result: ExtractionResult, clause_threshold: float):
    """Render the Clauses tab."""
    filtered = [c for c in result.clauses if c.confidence >= clause_threshold]

    if not filtered:
        st.info("No clauses found above the confidence threshold.")
        return

    # Sort by confidence descending
    filtered.sort(key=lambda c: c.confidence, reverse=True)

    grouped: Dict[ClauseType, list] = {}
    for c in filtered:
        grouped.setdefault(c.clause_type, []).append(c)

    for clause_type, clauses in grouped.items():
        emoji = CLAUSE_EMOJIS.get(clause_type, "📄")
        st.markdown(
            f'<div class="glass-card">'
            f'<h4 style="margin:0 0 0.75rem 0;">'
            f'{emoji} {clause_type.value} ({len(clauses)})</h4>',
            unsafe_allow_html=True,
        )
        for clause in clauses:
            preview = clause.text[:300] + ("…" if len(clause.text) > 300 else "")
            conf_col = _conf_color(clause.confidence)
            st.markdown(
                f'<div style="padding:0.6rem 0;border-bottom:1px solid rgba(255,255,255,0.06);">'
                f'  <div style="font-size:0.88rem;color:#cbd5e1;line-height:1.6;'
                f'margin-bottom:0.35rem;">{preview}</div>'
                f'  <div style="display:flex;align-items:center;gap:0.75rem;">'
                f'    {render_clause_tag(clause_type.value)}'
                f'    <div style="flex:1;">{_conf_bar(clause.confidence)}</div>'
                f'    <div style="font-size:0.82rem;color:{conf_col};font-weight:600;">'
                f'    {clause.confidence:.0%}</div>'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    # Table
    st.markdown("---")
    st.subheader("📊 Export Table")
    rows = [
        {
            "Type": c.clause_type.value,
            "Text Preview": c.text[:120] + ("…" if len(c.text) > 120 else ""),
            "Confidence": f"{c.confidence:.2%}",
        }
        for c in filtered
    ]
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    csv = df.to_csv(index=False)
    st.download_button(
        "⬇️ Download Clauses CSV",
        data=csv,
        file_name="clauses.csv",
        mime="text/csv",
    )


def render_json_tab(result: ExtractionResult):
    """Render raw JSON export tab."""
    result_dict = result.to_dict()
    json_str = json.dumps(result_dict, indent=2, default=str)
    st.code(json_str, language="json")
    st.download_button(
        "⬇️ Download Full JSON",
        data=json_str,
        file_name="contract_analysis.json",
        mime="application/json",
    )


def render_text_tab(result: ExtractionResult):
    """Render preprocessed text tab."""
    st.text_area(
        "Preprocessed Contract Text",
        value=result.text[:5000] + ("…" if len(result.text) > 5000 else ""),
        height=400,
    )
    st.caption(f"Total characters: {len(result.text):,}")


def render_results(result: ExtractionResult, entity_threshold: float, clause_threshold: float):
    """Render the full result UI."""
    st.markdown("---")
    st.subheader("📈 Analysis Overview")
    render_summary_row(result, entity_threshold, clause_threshold)

    st.markdown("---")
    tabs = st.tabs(["🏷️ Entities", "📋 Clauses", "📄 Preprocessed Text", "🔧 JSON Export"])

    with tabs[0]:
        render_entities_tab(result, entity_threshold)
    with tabs[1]:
        render_clauses_tab(result, clause_threshold)
    with tabs[2]:
        render_text_tab(result)
    with tabs[3]:
        render_json_tab(result)


# ─────────────────────────────────────────────────────────────────────────────
# Input panels
# ─────────────────────────────────────────────────────────────────────────────

SAMPLE_CONTRACTS_DIR = Path(__file__).parent.parent / "data" / "raw_contracts"


def input_upload(pipeline, entity_threshold, clause_threshold):
    """File upload input panel."""
    uploaded = st.file_uploader(
        "Upload a contract file (PDF, TXT, PNG, JPG)",
        type=["pdf", "txt", "png", "jpg", "jpeg", "tiff"],
        key="file_uploader",
    )
    if uploaded and st.button("🔍 Analyse Contract", key="btn_upload"):
        with st.spinner("🧠 Analysing your contract…"):
            # Save to temp file for pipeline
            suffix = Path(uploaded.name).suffix
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(uploaded.read())
                tmp_path = tmp.name

            try:
                t0 = time.time()
                result = pipeline.analyze_document(tmp_path)
                st.session_state["analysis_time"] = time.time() - t0
                st.session_state["result"] = result
                st.session_state["source_name"] = uploaded.name
            except Exception as exc:
                st.error(f"❌ Analysis failed: {exc}")
                logger.exception(exc)
            finally:
                Path(tmp_path).unlink(missing_ok=True)


def input_paste(pipeline, entity_threshold, clause_threshold):
    """Paste text input panel."""
    text = st.text_area(
        "Paste contract text here",
        height=280,
        placeholder="Enter or paste your legal contract text…",
        key="text_paste",
    )
    if st.button("🔍 Analyse Text", key="btn_paste"):
        if not text.strip():
            st.warning("Please enter some text first.")
            return
        with st.spinner("🧠 Analysing your contract…"):
            try:
                result = run_analysis(text, pipeline, entity_threshold, clause_threshold)
                st.session_state["result"] = result
                st.session_state["source_name"] = "Pasted Text"
            except Exception as exc:
                st.error(f"❌ Analysis failed: {exc}")
                logger.exception(exc)


def input_samples(pipeline, entity_threshold, clause_threshold):
    """Sample contract selector."""
    sample_files = sorted(SAMPLE_CONTRACTS_DIR.glob("*.txt"))

    if not sample_files:
        st.warning("No sample contracts found in data/raw_contracts/")
        return

    names = [f.name for f in sample_files]
    selected = st.selectbox("Choose a sample contract", names, key="sample_select")
    selected_path = SAMPLE_CONTRACTS_DIR / selected

    # Preview
    with open(selected_path, "r", encoding="utf-8") as fh:
        preview_text = fh.read()
    with st.expander("Preview contract text", expanded=False):
        st.text(preview_text[:1500] + ("…" if len(preview_text) > 1500 else ""))

    if st.button("🔍 Analyse Sample Contract", key="btn_sample"):
        with st.spinner(f"🧠 Analysing '{selected}'…"):
            try:
                t0 = time.time()
                result = pipeline.analyze_document(selected_path)
                st.session_state["analysis_time"] = time.time() - t0
                st.session_state["result"] = result
                st.session_state["source_name"] = selected
            except Exception as exc:
                st.error(f"❌ Analysis failed: {exc}")
                logger.exception(exc)


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    _init_state()

    # ── Header ──────────────────────────────────────────────────────────────
    st.markdown(
        '<h1 class="main-header">⚖️ Contract Analysis System</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="sub-header">AI-powered NLP • Named Entity Extraction • Clause Classification</p>',
        unsafe_allow_html=True,
    )

    # ── Sidebar ──────────────────────────────────────────────────────────────
    input_method, entity_threshold, clause_threshold = render_sidebar()

    # ── Load pipeline ────────────────────────────────────────────────────────
    with st.spinner("⚡ Loading NLP pipeline…"):
        try:
            pipeline = load_pipeline()
        except Exception as exc:
            st.error(f"Failed to load pipeline: {exc}")
            logger.exception(exc)
            st.stop()

    # ── Input panels ─────────────────────────────────────────────────────────
    col_in, col_out = st.columns([1, 1], gap="large")

    with col_in:
        st.subheader("📥 Input")
        if input_method == "Upload File":
            input_upload(pipeline, entity_threshold, clause_threshold)
        elif input_method == "Paste Text":
            input_paste(pipeline, entity_threshold, clause_threshold)
        else:
            input_samples(pipeline, entity_threshold, clause_threshold)

    # ── Results ───────────────────────────────────────────────────────────────
    result: Optional[ExtractionResult] = st.session_state.get("result")
    if result:
        with col_out:
            st.subheader(f"📤 Results — {st.session_state.get('source_name', '')}")
            badge_row = " ".join(
                render_entity_badge(e.entity_type.value, e.text)
                for e in result.entities[:6]
                if e.confidence >= entity_threshold
            )
            if badge_row:
                st.markdown(badge_row, unsafe_allow_html=True)

        render_results(result, entity_threshold, clause_threshold)
    else:
        # Placeholder when no analysis has been run yet
        with col_out:
            st.markdown(
                '<div class="glass-card" style="text-align:center;padding:3rem;">'
                '<div style="font-size:3rem;">📄</div>'
                '<h3 style="color:#94a3b8;margin-top:1rem;">No Analysis Yet</h3>'
                '<p style="color:#64748b;">Upload a file, paste text, or pick a sample<br>'
                'and click "Analyse" to get started.</p>'
                '</div>',
                unsafe_allow_html=True,
            )


if __name__ == "__main__":
    main()