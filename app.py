import streamlit as st
from database.schema import create_tables
from views.single_dashboard import show_single_dashboard

st.set_page_config(
    page_title='PM Management Dashboard',
    page_icon='⚙️',
    layout='wide',
    initial_sidebar_state='collapsed',
)

@st.cache_resource
def initialize_database():
    create_tables()
    return True

initialize_database()

st.markdown(r'''
<style>

:root {
    color-scheme: light;
    --page-bg: #F3F5F9;
    --card-bg: #FFFFFF;
    --text-main: #202938;
    --text-muted: #737D8C;
    --border: #E4E7EC;
    --blue: #2864E8;
    --blue-light: #EEF3FF;
}

/* Main application background */
html, body, [data-testid="stApp"],
[data-testid="stAppViewContainer"] {
    background: var(--page-bg) !important;
    color: var(--text-main) !important;
    font-family: "Inter", "Segoe UI", Arial, sans-serif !important;
}

/* Hide Streamlit navigation */
[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
}

/* Main content spacing — fixes clipped heading */
.block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 1500px !important;
    padding: 2.2rem 2rem 2.5rem !important;
    overflow: visible !important;
}

/* Streamlit top header */
[data-testid="stHeader"] {
    background: var(--page-bg) !important;
    height: 0 !important;
}

/* General typography */
h1, h2, h3, h4, p, label, li {
    color: var(--text-main);
    font-family: "Inter", "Segoe UI", Arial, sans-serif !important;
}

/* Dashboard heading */
.dash-title {
    font-family: "Inter", "Segoe UI", Arial, sans-serif !important;
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: -0.045em;
    line-height: 1.4;
    padding-top: 0.15rem;
    padding-bottom: 0.1rem;
    color: #202938;
    overflow: visible;
}

.dash-subtitle {
    color: #788292;
    font-size: 0.84rem;
    font-weight: 400;
    line-height: 1.6;
    margin-top: 0.25rem;
}

/* KPI cards */
.kpi {
    background: #FFFFFF;
    border: 1px solid #E5E8EF;
    border-top: 5px solid #2864E8;
    border-radius: 13px;
    padding: 1rem 1.2rem 0.9rem;
    min-height: 118px;
    box-shadow: 0 3px 10px rgba(30, 41, 59, 0.035);
}

.kpi.amber {
    border-top-color: #F59E0B;
}

.kpi.red {
    border-top-color: #DC2626;
}

.kpi.green {
    border-top-color: #16A34A;
}

.kpi-label {
    color: #737D8C;
    font-size: 0.82rem;
    font-weight: 650;
}

.kpi-value {
    color: #202938;
    font-size: 2.3rem;
    line-height: 1.3;
    font-weight: 800;
    margin: 0.2rem 0;
    letter-spacing: -0.04em;
}

.kpi-hint {
    color: #858E9B;
    font-size: 0.76rem;
}

/* Panel headings */
.panel-head {
    font-size: 1rem;
    font-weight: 750;
    color: #273142;
    padding: 0.1rem 0 0.65rem;
    letter-spacing: -0.015em;
}

/* Count labels */
.count {
    font-size: 0.68rem;
    font-weight: 750;
    padding: 0.2rem 0.5rem;
    border-radius: 999px;
    margin-left: 0.45rem;
    vertical-align: 2px;
}

.redcount {
    color: #B42318;
    background: #FEE4E2;
}

.ambercount {
    color: #A15C07;
    background: #FEF0C7;
}

/* Status colors */
.late {
    color: #C62828;
    font-weight: 750;
}

.soon {
    color: #B76A08;
    font-weight: 750;
}

/* Table separators */
.rowline {
    border-bottom: 1px solid #EEF0F3;
    margin: 0.3rem 0 0.5rem;
}

/* Email notification rows */
.statline {
    display: flex;
    justify-content: space-between;
    border-bottom: 1px solid #EEF0F3;
    padding: 0.58rem 0.1rem;
    font-size: 0.83rem;
}

.statline span {
    color: #687385;
}

.statline b {
    color: #293344;
    font-weight: 650;
}

/* Dashboard panels */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF !important;
    border: 1px solid #E4E7EC !important;
    border-radius: 14px !important;
    padding: 1rem 1.05rem !important;
    box-shadow: 0 3px 12px rgba(16, 24, 40, 0.035);
}

/* Standard buttons */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
    min-height: 39px;
    border: 1px solid #D0D5DD !important;
    border-radius: 9px !important;
    background: #FFFFFF !important;
    color: #273142 !important;
    font-weight: 650 !important;
    font-size: 0.83rem !important;
    font-family: "Inter", "Segoe UI", Arial, sans-serif !important;
    transition: all 0.18s ease;
}

/* Button hover */
.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: #2864E8 !important;
    background: #F1F5FF !important;
    color: #2457C5 !important;
}

/* Primary buttons */
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: #2864E8 !important;
    border-color: #2864E8 !important;
    color: #FFFFFF !important;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    background: #1F55CE !important;
    border-color: #1F55CE !important;
}

/* Inputs */
.stTextInput input,
.stTextArea textarea,
.stSelectbox [data-baseweb="select"] {
    background: #FFFFFF !important;
    color: #202938 !important;
    border-color: #D0D5DD !important;
    border-radius: 8px !important;
}

/* Data tables */
[data-testid="stDataFrame"] {
    border: 1px solid #E4E7EC;
    border-radius: 9px;
    overflow: hidden;
}

/* Charts */
[data-testid="stPlotlyChart"] {
    background: transparent !important;
}

/* Dialogs */
[data-testid="stDialog"] {
    border-radius: 16px !important;
}

[data-testid="stDialog"] [data-testid="stVerticalBlockBorderWrapper"] {
    box-shadow: none;
}

/* Captions */
[data-testid="stCaptionContainer"] p {
    color: #788292 !important;
}

/* Hide footer */
footer {
    visibility: hidden;
}

/* Responsive layout */
@media (max-width: 1000px) {
    .block-container,
    [data-testid="stMainBlockContainer"] {
        padding: 1.5rem 1rem 2rem !important;
    }

    .dash-title {
        font-size: 1.55rem;
    }
}

</style>
''', unsafe_allow_html=True)

show_single_dashboard()
