"""
Premium CSS theme for Flight Delay Risk Predictor.
Deep Navy + Teal/Cyan aviation dashboard design with animations.
"""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&display=swap');

/* ========== KEYFRAME ANIMATIONS ========== */
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(25px); }
    to   { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
    from { opacity: 0; }
    to   { opacity: 1; }
}
@keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 15px rgba(6,182,212,0.15); }
    50%      { box-shadow: 0 0 30px rgba(6,182,212,0.35); }
}
@keyframes shimmer {
    0%   { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}
@keyframes spin {
    to { transform: rotate(360deg); }
}
@keyframes scaleIn {
    from { opacity: 0; transform: scale(0.85); }
    to   { opacity: 1; transform: scale(1); }
}
@keyframes gradientShift {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
@keyframes float {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-6px); }
}

/* ========== GLOBAL ========== */
html, body, [class*="st-"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}
.stApp {
    background: linear-gradient(160deg, #070B14 0%, #0B1120 30%, #0F172A 60%, #0B1120 100%);
    background-attachment: fixed;
    color: #E2E8F0;
    min-height: 100vh;
}

/* Ambient glow */
.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image:
        radial-gradient(ellipse at 15% 85%, rgba(6,182,212,0.04) 0%, transparent 55%),
        radial-gradient(ellipse at 85% 15%, rgba(56,189,248,0.03) 0%, transparent 50%),
        radial-gradient(ellipse at 50% 50%, rgba(6,182,212,0.015) 0%, transparent 70%);
    pointer-events: none;
    z-index: 0;
}

/* Hide default Streamlit chrome */
header[data-testid="stHeader"] { background: transparent !important; }
footer { display: none !important; }
#MainMenu { display: none !important; }

/* ========== HERO HEADER ========== */
.hero-section {
    text-align: center;
    padding: 3rem 2rem 2.5rem 2rem;
    margin-bottom: 2rem;
    position: relative;
    animation: fadeIn 0.8s ease-out;
    background: linear-gradient(180deg, rgba(6,182,212,0.06) 0%, rgba(6,182,212,0.01) 60%, transparent 100%);
}
.hero-section::after {
    content: '';
    position: absolute;
    bottom: 0; left: 8%; right: 8%;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(6,182,212,0.3), rgba(56,189,248,0.2), rgba(6,182,212,0.3), transparent);
}
.hero-icon {
    font-size: 3rem;
    margin-bottom: 0.5rem;
    animation: float 3s ease-in-out infinite;
    filter: drop-shadow(0 0 15px rgba(6,182,212,0.35));
}
.hero-section h1 {
    font-size: 2.6rem;
    font-weight: 900;
    color: #F1F5F9;
    letter-spacing: -1px;
    margin: 0 0 0.4rem 0;
    line-height: 1.15;
    animation: fadeInUp 0.9s ease-out 0.1s both;
}
.hero-section h1 .accent {
    background: linear-gradient(135deg, #06B6D4, #38BDF8, #06B6D4);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: gradientShift 4s ease infinite;
}
.hero-section .tagline {
    color: rgba(148,163,184,0.7);
    font-size: 0.9rem;
    font-weight: 400;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    animation: fadeInUp 1s ease-out 0.2s both;
}

/* ========== SECTION HEADER ========== */
.section-header {
    background: rgba(15, 23, 42, 0.6);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(6,182,212,0.1);
    border-radius: 16px 16px 0 0;
    border-bottom: 1px solid rgba(6,182,212,0.06);
    padding: 1rem 1.6rem 0.6rem 1.6rem;
    margin-top: 1.5rem;
    position: relative;
    animation: fadeInUp 0.6s ease-out both;
}
.section-header::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 4px; height: 100%;
    background: linear-gradient(180deg, #06B6D4, #38BDF8);
    border-radius: 16px 0 0 0;
}
.section-header .card-title {
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 2.5px;
    color: #22D3EE;
    padding-left: 0.3rem;
    margin: 0;
}

/* ========== ROUTE DISPLAY ========== */
.route-display {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1rem;
    padding: 0.8rem 1rem;
    margin: 0.5rem 0 1rem 0;
    animation: fadeInUp 0.6s ease-out 0.3s both;
    background: rgba(6,182,212,0.03);
    border-radius: 12px;
    border: 1px solid rgba(6,182,212,0.06);
}
.route-code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.6rem;
    font-weight: 800;
    color: #F1F5F9;
    letter-spacing: 2px;
}
.route-arrow {
    color: #06B6D4;
    font-size: 1.1rem;
    letter-spacing: 1px;
}
.route-plane {
    font-size: 1.3rem;
    display: inline-block;
    filter: drop-shadow(0 0 6px rgba(6,182,212,0.4));
    animation: float 2.5s ease-in-out infinite;
}

/* ========== RESULT PANEL ========== */
.result-panel {
    background: rgba(15, 23, 42, 0.7);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(6,182,212,0.15);
    border-radius: 18px;
    padding: 1.8rem 1.2rem;
    text-align: center;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
    animation: scaleIn 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
    transition: transform 0.3s ease, box-shadow 0.3s ease, border-color 0.3s ease;
    box-shadow: 0 4px 25px rgba(0,0,0,0.25), 0 0 10px rgba(6,182,212,0.06);
}
.result-panel:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.35), 0 0 20px rgba(6,182,212,0.12);
    border-color: rgba(6,182,212,0.3);
}
.result-panel::after {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, #06B6D4, #38BDF8, #06B6D4, transparent);
    background-size: 200% auto;
    animation: shimmer 3s linear infinite;
}
.result-panel .result-label {
    font-size: 0.68rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 2.5px;
    color: rgba(148,163,184,0.5);
    margin-bottom: 0.5rem;
}
.result-panel .result-value {
    font-size: 3rem;
    font-weight: 900;
    margin: 0.2rem 0;
    line-height: 1;
    font-family: 'JetBrains Mono', monospace;
    animation: scaleIn 0.7s cubic-bezier(0.22, 1, 0.36, 1) 0.15s both;
}
.result-panel .result-value.val-green {
    color: #34D399;
    text-shadow: 0 0 25px rgba(52,211,153,0.3);
}
.result-panel .result-value.val-amber {
    color: #FBBF24;
    text-shadow: 0 0 25px rgba(251,191,36,0.3);
}
.result-panel .result-value.val-red {
    color: #FB7185;
    text-shadow: 0 0 25px rgba(251,113,133,0.3);
}
.result-panel .result-value.val-white { color: #F1F5F9; }
.result-panel .result-value.val-dim { color: rgba(148,163,184,0.7); }

/* Risk badges */
.risk-badge {
    display: inline-block;
    padding: 0.4rem 1.4rem;
    border-radius: 100px;
    font-weight: 700;
    font-size: 0.82rem;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    transition: all 0.3s ease;
}
.risk-low {
    background: rgba(52, 211, 153, 0.1);
    color: #34D399;
    border: 1px solid rgba(52, 211, 153, 0.3);
    box-shadow: 0 0 12px rgba(52, 211, 153, 0.08);
}
.risk-medium {
    background: rgba(251, 191, 36, 0.1);
    color: #FBBF24;
    border: 1px solid rgba(251, 191, 36, 0.3);
    box-shadow: 0 0 12px rgba(251, 191, 36, 0.08);
}
.risk-high {
    background: rgba(251, 113, 133, 0.12);
    color: #FB7185;
    border: 1px solid rgba(251, 113, 133, 0.4);
    box-shadow: 0 0 12px rgba(251, 113, 133, 0.1);
    animation: pulseGlow 2.5s ease-in-out infinite;
}

/* ========== ALERT BOXES ========== */
.alert-box {
    border-radius: 14px;
    padding: 1.1rem 1.4rem;
    margin: 1rem 0;
    display: flex;
    align-items: center;
    gap: 0.8rem;
    animation: fadeInUp 0.4s ease-out both;
    backdrop-filter: blur(10px);
}
.alert-success {
    background: rgba(52, 211, 153, 0.07);
    border: 1px solid rgba(52, 211, 153, 0.2);
    color: #34D399;
}
.alert-warning {
    background: rgba(251, 191, 36, 0.07);
    border: 1px solid rgba(251, 191, 36, 0.2);
    color: #FBBF24;
}
.alert-danger {
    background: rgba(251, 113, 133, 0.07);
    border: 1px solid rgba(251, 113, 133, 0.2);
    color: #FB7185;
}
.alert-box .alert-icon { font-size: 1.3rem; flex-shrink: 0; }
.alert-box .alert-text {
    font-size: 0.88rem;
    font-weight: 500;
    line-height: 1.5;
}

/* ========== CONFIDENCE BAR ========== */
.conf-track {
    background: rgba(148,163,184,0.08);
    border-radius: 8px;
    height: 8px;
    width: 100%;
    overflow: hidden;
    margin-top: 0.8rem;
}
.conf-fill {
    height: 100%;
    border-radius: 8px;
    background: linear-gradient(90deg, #06B6D4, #38BDF8, #06B6D4);
    background-size: 200% auto;
    animation: shimmer 2.5s linear infinite;
    transition: width 1.2s cubic-bezier(0.22, 1, 0.36, 1);
    box-shadow: 0 0 6px rgba(6,182,212,0.4);
}

/* ========== INDICATOR CARDS ========== */
.ind-card {
    background: rgba(15, 23, 42, 0.5);
    border: 1px solid rgba(148,163,184,0.08);
    border-radius: 14px;
    padding: 1.2rem;
    text-align: center;
    transition: all 0.3s ease;
    animation: fadeInUp 0.5s ease-out both;
}
.ind-card:hover {
    background: rgba(15, 23, 42, 0.7);
    border-color: rgba(6,182,212,0.2);
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(0,0,0,0.25);
}
.ind-card .ind-icon { font-size: 1.2rem; margin-bottom: 0.3rem; }
.ind-card .ind-val {
    font-size: 1.6rem;
    font-weight: 800;
    color: #F1F5F9;
    font-family: 'JetBrains Mono', monospace;
}
.ind-card .ind-lbl {
    font-size: 0.62rem;
    color: rgba(148,163,184,0.45);
    text-transform: uppercase;
    letter-spacing: 1.5px;
    margin-top: 0.25rem;
}

/* ========== LOADING SPINNER ========== */
.loading-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 3rem;
    animation: fadeIn 0.3s ease-out;
}
.spinner-wrap {
    position: relative;
    width: 56px;
    height: 56px;
    margin-bottom: 1.2rem;
}
.spinner-wrap .ring-outer {
    position: absolute;
    inset: 0;
    border: 2px solid transparent;
    border-top-color: rgba(6,182,212,0.25);
    border-radius: 50%;
    animation: spin 1.5s linear infinite reverse;
}
.spinner-wrap .ring-inner {
    position: absolute;
    inset: 6px;
    border: 3px solid rgba(148,163,184,0.06);
    border-top-color: #06B6D4;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
}
.loading-text {
    color: rgba(148,163,184,0.5);
    font-size: 0.82rem;
    font-weight: 500;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* ========== SIDEBAR ========== */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #070B14 0%, #0B1120 100%) !important;
    border-right: 1px solid rgba(6,182,212,0.06) !important;
}
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] .stMarkdown h2 {
    color: #22D3EE !important;
    font-size: 0.78rem !important;
    text-transform: uppercase;
    letter-spacing: 2.5px;
    font-weight: 700;
}

/* Sidebar metric badges */
.sb-metrics {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
    margin-top: 0.8rem;
}
.sb-metric {
    background: rgba(6, 182, 212, 0.05);
    border: 1px solid rgba(6, 182, 212, 0.1);
    border-radius: 12px;
    padding: 0.65rem 0.4rem;
    text-align: center;
    transition: all 0.3s ease;
}
.sb-metric:hover {
    background: rgba(6, 182, 212, 0.08);
    border-color: rgba(6, 182, 212, 0.2);
    transform: scale(1.03);
}
.sb-metric .sb-val {
    font-size: 1.15rem;
    font-weight: 800;
    color: #F1F5F9;
    font-family: 'JetBrains Mono', monospace;
}
.sb-metric .sb-lbl {
    font-size: 0.58rem;
    color: rgba(148,163,184,0.4);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.sb-metric-wide { grid-column: span 2; }

/* ========== BUTTONS ========== */
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #0891B2 0%, #06B6D4 50%, #22D3EE 100%) !important;
    color: #0B1120 !important;
    border: none !important;
    border-radius: 14px !important;
    font-weight: 800 !important;
    padding: 0.85rem 2.5rem !important;
    font-size: 0.95rem !important;
    letter-spacing: 1.5px !important;
    text-transform: uppercase !important;
    transition: all 0.4s cubic-bezier(0.22, 1, 0.36, 1) !important;
    box-shadow: 0 4px 20px rgba(6,182,212,0.25) !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
    background: linear-gradient(135deg, #06B6D4 0%, #22D3EE 50%, #67E8F9 100%) !important;
    transform: translateY(-3px) scale(1.01) !important;
    box-shadow: 0 12px 40px rgba(6,182,212,0.4) !important;
}
.stButton > button[kind="primary"]:active,
.stButton > button[data-testid="stBaseButton-primary"]:active {
    transform: translateY(-1px) scale(0.99) !important;
}

/* ========== INPUTS ========== */
.stTextInput input, .stNumberInput input, .stDateInput input {
    background: rgba(15, 23, 42, 0.5) !important;
    border: 1px solid rgba(148,163,184,0.1) !important;
    border-radius: 12px !important;
    color: #E2E8F0 !important;
    transition: all 0.3s ease !important;
    padding: 0.55rem 0.8rem !important;
}
.stTextInput input:focus, .stNumberInput input:focus, .stDateInput input:focus {
    border-color: #06B6D4 !important;
    box-shadow: 0 0 0 3px rgba(6,182,212,0.1), 0 4px 12px rgba(0,0,0,0.15) !important;
}
.stTextInput input:hover, .stNumberInput input:hover, .stDateInput input:hover {
    border-color: rgba(148,163,184,0.2) !important;
}
.stSlider [data-testid="stThumbValue"] { color: #22D3EE !important; }

label, .stTextInput label, .stNumberInput label, .stSlider label,
.stCheckbox label, .stDateInput label {
    color: rgba(148,163,184,0.55) !important;
    font-size: 0.76rem !important;
    font-weight: 500 !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
}

/* ========== DIVIDER ========== */
.teal-line {
    border: none;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(6,182,212,0.35), rgba(56,189,248,0.2), rgba(6,182,212,0.35), transparent);
    margin: 2rem 0;
    animation: fadeIn 0.5s ease-out;
}

/* ========== ABOUT CARD ========== */
.about-card {
    background: rgba(6,182,212,0.04);
    border: 1px solid rgba(6,182,212,0.08);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-top: 0.5rem;
    font-size: 0.85rem;
    line-height: 1.6;
    color: rgba(148,163,184,0.7);
}

/* ========== FOOTER ========== */
.app-footer {
    text-align: center;
    color: rgba(148,163,184,0.2);
    font-size: 0.7rem;
    margin-top: 3rem;
    padding-bottom: 2rem;
    letter-spacing: 1.5px;
    animation: fadeIn 1s ease-out 0.5s both;
}

/* Expander styling */
details {
    background: rgba(15, 23, 42, 0.5) !important;
    border: 1px solid rgba(148,163,184,0.06) !important;
    border-radius: 12px !important;
}
details summary span {
    color: rgba(148,163,184,0.45) !important;
    font-size: 0.85rem !important;
}
details summary:hover span {
    color: rgba(148,163,184,0.7) !important;
}

/* ========== RESPONSIVE ========== */
@media (max-width: 768px) {
    .hero-section h1 { font-size: 1.9rem; }
    .hero-section .tagline { font-size: 0.75rem; letter-spacing: 1.5px; }
    .result-panel .result-value { font-size: 2.2rem; }
    .route-code { font-size: 1.2rem; }
}
</style>
"""
