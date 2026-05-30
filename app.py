import os
import json
import time
import datetime
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from style import CUSTOM_CSS


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
ARTIFACT_DIR = "artifacts_auc3"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_artifacts(artifact_dir: str = ARTIFACT_DIR):
    """Load saved model artifacts."""
    pre = joblib.load(os.path.join(artifact_dir, "preprocess.joblib"))
    model = joblib.load(os.path.join(artifact_dir, "best_model.joblib"))
    meta = joblib.load(os.path.join(artifact_dir, "feature_metadata.joblib"))
    return pre, model, meta


def load_training_summary(artifact_dir: str = ARTIFACT_DIR):
    """Load training summary JSON for display."""
    path = os.path.join(artifact_dir, "training_summary.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def risk_category(p_delay: float) -> str:
    if p_delay < 0.33:
        return "Low"
    if p_delay < 0.66:
        return "Medium"
    return "High"


def risk_badge_class(cat: str) -> str:
    return {"Low": "risk-low", "Medium": "risk-medium", "High": "risk-high"}.get(cat, "")


def val_color_class(cat: str) -> str:
    return {"Low": "val-green", "Medium": "val-amber", "High": "val-red"}.get(cat, "val-white")


def alert_class(cat: str) -> str:
    return {"Low": "alert-success", "Medium": "alert-warning", "High": "alert-danger"}.get(cat, "")


def alert_info(cat: str, p_delay: float) -> tuple:
    """Return (icon_html, message) for a given risk category."""
    data = {
        "Low": (
            "&#x2705;",
            f"Low delay risk ({p_delay:.1%}). Conditions look favorable for on-time departure.",
        ),
        "Medium": (
            "&#x26A0;&#xFE0F;",
            f"Moderate delay risk ({p_delay:.1%}). Some operational factors suggest potential delays.",
        ),
        "High": (
            "&#x1F6A8;",
            f"High delay risk ({p_delay:.1%}). Multiple factors indicate a significant chance of delay.",
        ),
    }
    return data.get(cat, ("?", ""))


def _lookup_origin_hour_mean(df_lookup: pd.DataFrame, origin: str, hour: int, value_col: str) -> float:
    if df_lookup is None or df_lookup.empty:
        return 0.0
    row = df_lookup[(df_lookup["origin"] == origin) & (df_lookup["hour"] == hour)]
    if row.empty:
        row2 = df_lookup[df_lookup["origin"] == origin]
        if row2.empty:
            return float(df_lookup[value_col].mean())
        return float(row2[value_col].mean())
    return float(row[value_col].iloc[0])


def build_feature_row(
    *,
    airline: str,
    origin: str,
    destination: str,
    scheduled_time: str,
    distance: float,
    weather_severity: float,
    previous_delay: float,
    current_dep_delay: float,
    turnaround_buffer_min: float,
    is_holiday: bool,
    day_of_week: int,
    month: int,
    meta: Dict,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """Build a single-row feature DataFrame matching the training pipeline."""
    s = str(scheduled_time).strip().replace(":", "").zfill(4)
    hour = int(s[:2]) if s[:2].isdigit() else 0

    is_peak = 1 if hour in [6, 7, 8, 9, 16, 17, 18, 19] else 0

    traffic_lookup = meta.get("traffic_lookup_origin_hour")
    rolling_lookup = meta.get("rolling_lookup_origin_hour")
    congestion = _lookup_origin_hour_mean(traffic_lookup, origin, hour, "airport_traffic_index")
    rolling_3h = _lookup_origin_hour_mean(rolling_lookup, origin, hour, "rolling_delay_avg_3h")

    X = pd.DataFrame(
        [
            {
                "airline": airline,
                "origin": origin,
                "destination": destination,
                "distance": float(distance),
                "dep_hour": float(hour),
                "day_of_week": float(day_of_week),
                "month": float(month),
                "airport_traffic_index": float(congestion),
                "rolling_delay_avg_3h": float(rolling_3h),
                "weather_severity": float(weather_severity),
                "prev_flight_delay": float(previous_delay),
                "current_dep_delay": float(current_dep_delay),
                "turnaround_buffer_min": float(turnaround_buffer_min),
                "is_peak_hour": int(is_peak),
                "is_holiday": int(bool(is_holiday)),
            }
        ]
    )

    feature_cols = meta.get("feature_columns")
    if isinstance(feature_cols, list) and feature_cols:
        X = X.reindex(columns=feature_cols)

    derived = {
        "dep_hour": float(hour),
        "congestion_score": float(congestion),
        "rolling_delay_avg_3h": float(rolling_3h),
    }
    return X, derived


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Flight Delay Risk Predictor",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Hero Header
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-section">
        <h1>FLIGHT DELAY<br><span class="accent">RISK PREDICTOR</span></h1>
        <div class="tagline">AI-Powered Delay Probability Estimation</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## Model Performance")
    artifact_dir = ARTIFACT_DIR
    summary = load_training_summary(artifact_dir)
    if summary:
        best = summary.get("best_model", "N/A")
        st.markdown(f"**Best model:** `{best}`")
        st.markdown(f"**Target:** `{summary.get('target', 'N/A')}`")

        results = summary.get("results", [])
        if results:
            best_result = next((r for r in results if r["model"] == best), results[0])
            sb_html = '<div class="sb-metrics">'
            for key, label in [("roc_auc", "AUC"), ("accuracy", "ACC"), ("f1", "F1"), ("precision", "PREC")]:
                val = best_result.get(key, 0)
                sb_html += f'<div class="sb-metric"><div class="sb-val">{val:.3f}</div><div class="sb-lbl">{label}</div></div>'
            rec_val = best_result.get("recall", 0)
            sb_html += f'<div class="sb-metric sb-metric-wide"><div class="sb-val">{rec_val:.3f}</div><div class="sb-lbl">Recall</div></div>'
            sb_html += "</div>"
            st.markdown(sb_html, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("## About")
    st.markdown(
        '<div class="about-card">'
        "Predict flight delays before they happen using intelligent machine learning "
        "powered by real aviation data.<br><br>"
        "Make smarter operational decisions, reduce disruptions, and deliver a smoother "
        "travel experience."
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="app-footer">SCIKIT-LEARN + STREAMLIT</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Load artifacts
# ---------------------------------------------------------------------------
try:
    preprocessor, model, meta = load_artifacts(artifact_dir)
except Exception as e:
    st.markdown(
        f"""
        <div class="alert-box alert-danger">
            <span class="alert-icon">&#10060;</span>
            <span class="alert-text">
                <strong>Artifacts not found or failed to load.</strong><br>
                {str(e)}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# ---------------------------------------------------------------------------
# Main two-column layout
# ---------------------------------------------------------------------------
left_col, right_col = st.columns([3, 2], gap="large")

with left_col:
    # --- Flight Details ---
    st.markdown(
        '<div class="section-header"><div class="card-title">Flight Details</div></div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        airline = st.text_input("Airline Code", value="AA", help="e.g. AA, DL, UA, WN, B6")
    with c2:
        origin = st.text_input("Origin (IATA)", value="JFK", help="e.g. JFK, LAX, ORD, ATL")
    with c3:
        destination = st.text_input("Destination (IATA)", value="LAX", help="e.g. LAX, SFO, MIA, DFW")

    c4, c5, c6 = st.columns(3)
    with c4:
        scheduled_time = st.text_input("Departure Time (HH:MM)", value="09:30")
    with c5:
        distance = st.number_input("Distance (miles)", min_value=1.0, value=2475.0, step=50.0)
    with c6:
        flight_date = st.date_input("Flight Date", value=datetime.date.today())

    day_of_week = flight_date.weekday()
    month = flight_date.month

    # --- Route display ---
    origin_display = origin.strip().upper() or "---"
    dest_display = destination.strip().upper() or "---"
    st.markdown(
        f"""
        <div class="route-display">
            <span class="route-code">{origin_display}</span>
            <span class="route-arrow">&mdash;&mdash;</span>
            <span class="route-plane">&#9992;&#65039;</span>
            <span class="route-arrow">&mdash;&mdash;&#9654;</span>
            <span class="route-code">{dest_display}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

with right_col:
    # --- Operational Context ---
    st.markdown(
        '<div class="section-header"><div class="card-title">Operational Context</div></div>',
        unsafe_allow_html=True,
    )

    weather_severity = st.slider(
        "Weather Severity (0 - 1)",
        min_value=0.0, max_value=1.0, value=0.15, step=0.01,
        help="0 = clear skies, 1 = severe weather",
    )

    oc1, oc2 = st.columns(2)
    with oc1:
        previous_delay = st.number_input(
            "Prev. Flight Delay (min)", value=0.0, step=5.0,
            help="Delay of the aircraft's previous leg",
        )
    with oc2:
        current_dep_delay = st.number_input(
            "Current Dep. Delay (min)", value=0.0, step=5.0,
            help="Known gate delay at departure time",
        )

    oc3, oc4 = st.columns(2)
    with oc3:
        turnaround_buffer = st.number_input(
            "Turnaround Buffer (min)", value=45.0, step=5.0,
            help="Time between previous arrival and this departure",
        )
    with oc4:
        is_holiday = st.checkbox("Holiday", value=False)

# ---------------------------------------------------------------------------
# Predict Button (full width below both columns)
# ---------------------------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
predict_pressed = st.button("Predict Delay Risk", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# Prediction Results
# ---------------------------------------------------------------------------
if predict_pressed:
    # --- Animated loading spinner ---
    loading_ph = st.empty()
    loading_ph.markdown(
        """
        <div class="loading-container">
            <div class="spinner-wrap">
                <div class="ring-outer"></div>
                <div class="ring-inner"></div>
            </div>
            <div class="loading-text">Analyzing flight parameters...</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    time.sleep(1.2)

    X_row, derived = build_feature_row(
        airline=airline.strip().upper(),
        origin=origin.strip().upper(),
        destination=destination.strip().upper(),
        scheduled_time=scheduled_time.strip(),
        distance=float(distance),
        weather_severity=float(weather_severity),
        previous_delay=float(previous_delay),
        current_dep_delay=float(current_dep_delay),
        turnaround_buffer_min=float(turnaround_buffer),
        is_holiday=bool(is_holiday),
        day_of_week=day_of_week,
        month=month,
        meta=meta,
    )

    Xt = preprocessor.transform(X_row)
    if hasattr(Xt, "toarray"):
        Xt = Xt.toarray()
    p_delay = float(model.predict_proba(Xt)[:, 1][0])
    conf = float(abs(p_delay - 0.5) * 2)
    risk = risk_category(p_delay)
    badge_cls = risk_badge_class(risk)
    val_cls = val_color_class(risk)
    a_cls = alert_class(risk)
    a_icon, a_msg = alert_info(risk, p_delay)

    # Clear spinner
    loading_ph.empty()

    st.markdown('<hr class="teal-line">', unsafe_allow_html=True)

    # --- Alert box ---
    st.markdown(
        f"""
        <div class="alert-box {a_cls}">
            <span class="alert-text">{a_msg}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Main results row ---
    r1, r2, r3 = st.columns(3)
    with r1:
        st.markdown(
            f"""
            <div class="result-panel">
                <div class="result-label">Delay Probability</div>
                <div class="result-value {val_cls}">{p_delay:.1%}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r2:
        st.markdown(
            f"""
            <div class="result-panel">
                <div class="result-label">Risk Category</div>
                <div class="result-value val-white" style="font-size:2rem; margin-top:0.5rem;">
                    <span class="{badge_cls} risk-badge">{risk}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r3:
        st.markdown(
            f"""
            <div class="result-panel">
                <div class="result-label">Confidence</div>
                <div class="result-value val-dim">{conf:.0%}</div>
                <div class="conf-track">
                    <div class="conf-fill" style="width:{conf*100:.0f}%;"></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --- Operational indicators ---
    st.markdown(
        '<div class="section-header"><div class="card-title">Operational Indicators</div></div>',
        unsafe_allow_html=True,
    )
    o1, o2, o3 = st.columns(3)
    with o1:
        st.markdown(
            f"""
            <div class="ind-card">
                <div class="ind-val">{derived['congestion_score']:.3f}</div>
                <div class="ind-lbl">Airport Congestion</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with o2:
        st.markdown(
            f"""
            <div class="ind-card">
                <div class="ind-val">{derived['rolling_delay_avg_3h']:.1f}<span style="font-size:0.8rem; color:rgba(148,163,184,0.3);"> min</span></div>
                <div class="ind-lbl">Rolling Avg Delay (3H)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with o3:
        is_peak = derived["dep_hour"] in [6, 7, 8, 9, 16, 17, 18, 19]
        peak_txt = "YES" if is_peak else "NO"
        peak_color = "#FB7185" if is_peak else "#34D399"
        peak_icon = "&#128308;" if is_peak else "&#128994;"
        st.markdown(
            f"""
            <div class="ind-card">
                <div class="ind-val" style="color:{peak_color};">{peak_txt}</div>
                <div class="ind-lbl">Peak Hour</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --- Feature values expander ---
    with st.expander("View feature values sent to model"):
        st.dataframe(X_row, use_container_width=True)

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="app-footer">FLIGHT DELAY RISK PREDICTOR &bull; 2024 BTS DATASET &bull; SCIKIT-LEARN &bull; STREAMLIT</div>',
    unsafe_allow_html=True,
)
