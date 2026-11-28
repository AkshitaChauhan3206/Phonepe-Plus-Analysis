"""Colours and the page style of the dashboard. The whole page is dark so every text stays easy to read."""

# Page and card colours
BG = "#0A1226"
PANEL = "#101B36"
PANEL_2 = "#15224A"
LINE = "#26376B"
TEXT = "#E8EEFF"
MUTED = "#9DB0DB"
NIGHT = "#070D1E"

# Chart colours chosen to be bright on a dark background
SAFFRON = "#FFB02E"
AMBER = "#F29A0E"
GREEN = "#34D399"
RED = "#FF6B6B"
BLUE = "#5B8CFF"
TEAL = "#2EC4C9"
BERRY = "#F472B6"
SLATE = "#8EA2D8"
VIOLET = "#B79CFF"
SAND = "#E3C567"

CATEGORY_COLORS = [BLUE, SAFFRON, TEAL, BERRY, SLATE, GREEN, SAND, VIOLET]

FONT_STACK = "Public Sans, Segoe UI, Helvetica, Arial, sans-serif"
HEAD_FONT = "Bricolage Grotesque, Public Sans, Segoe UI, Arial, sans-serif"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Public+Sans:wght@400;500;600&display=swap');

html, body, [class*="css"], .stMarkdown, p, li, label {{ font-family: {FONT_STACK}; }}
.stApp {{ background: {BG}; color: {TEXT}; }}
.block-container {{ padding-top: 1.2rem; max-width: 1500px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.stMarkdown p, .stMarkdown li {{ color: {TEXT}; font-size: 0.98rem; }}
[data-testid="stCaptionContainer"] p {{ color: {MUTED}; font-size: 0.85rem; }}

/* sidebar control panel */
section[data-testid="stSidebar"] {{ background: {PANEL}; border-right: 1px solid {LINE}; }}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color: #D5E0FF; font-size: 0.86rem;
    font-weight: 500; }}
div[data-baseweb="select"] > div {{ background: {PANEL_2}; border-color: {LINE}; color: {TEXT}; }}
div[data-baseweb="select"] span {{ color: {TEXT}; }}
.panel-title {{ font-family: {HEAD_FONT}; font-weight: 700; font-size: 1.4rem; color: #FFFFFF; margin: 0; }}
.panel-sub {{ color: {MUTED}; font-size: 0.82rem; margin: 2px 0 12px 0; }}
.panel-group {{ color: {SAFFRON}; font-size: 0.74rem; letter-spacing: 0.09em; text-transform: uppercase;
    margin: 14px 0 2px 0; font-weight: 600; }}

/* project heading */
.hero {{ background: linear-gradient(120deg, {PANEL} 0%, #0F2152 100%); border: 1px solid {LINE};
    border-radius: 14px; padding: 20px 26px 16px 26px; display: flex; justify-content: space-between;
    align-items: flex-end; gap: 18px; flex-wrap: wrap; }}
.eyebrow {{ color: {SAFFRON}; font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase;
    font-weight: 600; margin-bottom: 4px; }}
.hero-title {{ font-family: {HEAD_FONT}; font-weight: 700; font-size: 2.7rem; line-height: 1.05;
    color: #FFFFFF; margin: 0; }}
.hero-title span {{ color: {SAFFRON}; }}
.hero-sub {{ color: {MUTED}; font-size: 1rem; margin-top: 6px; }}
.chips {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.chip {{ background: {PANEL_2}; border: 1px solid {LINE}; color: {TEXT}; border-radius: 999px;
    padding: 5px 12px; font-size: 0.82rem; }}
.tricolor {{ height: 4px; border-radius: 2px; margin: 10px 0 16px 0;
    background: linear-gradient(90deg, #FF9933 0 33.3%, #FFFFFF 33.3% 66.6%, #138808 66.6% 100%); }}

/* story line */
.story {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px; padding: 12px 18px;
    color: {TEXT}; font-size: 1.02rem; margin-bottom: 14px; }}
.story b {{ color: {SAFFRON}; }}

/* kpi cards */
.kpi {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px; padding: 12px 14px 8px 14px; }}
.kpi-label {{ color: {MUTED}; font-size: 0.74rem; letter-spacing: 0.06em; text-transform: uppercase; }}
.kpi-value {{ font-family: {HEAD_FONT}; font-weight: 700; font-size: 1.75rem; color: #FFFFFF;
    line-height: 1.2; }}
.kpi-delta {{ font-size: 0.83rem; font-weight: 600; margin-bottom: 4px; }}
.up {{ color: {GREEN}; }}
.down {{ color: {RED}; }}
.flat {{ color: {MUTED}; }}

/* section headings */
.section {{ display: flex; align-items: center; gap: 10px; margin: 22px 0 6px 0; }}
.section::before {{ content: ""; width: 10px; height: 10px; border-radius: 50%; background: {SAFFRON};
    box-shadow: 0 0 10px {SAFFRON}; }}
.section-title {{ font-family: {HEAD_FONT}; font-weight: 700; font-size: 1.35rem; color: #FFFFFF; }}
.section-note {{ color: {MUTED}; font-size: 0.9rem; margin: -2px 0 8px 20px; }}

.chart-title {{ font-family: {HEAD_FONT}; font-weight: 700; font-size: 1.05rem; color: #FFFFFF;
    margin: 12px 0 0 0; }}
.chart-note {{ color: {MUTED}; font-size: 0.84rem; margin-bottom: 4px; }}

/* every chart sits on its own card */
[data-testid="stPlotlyChart"] {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px;
    padding: 6px 6px 2px 6px; }}

/* the map stage */
.stage-head {{ background: {NIGHT}; color: #FFFFFF; border: 1px solid {LINE}; border-bottom: none;
    border-radius: 12px 12px 0 0; padding: 10px 16px 0 16px; font-family: {HEAD_FONT};
    font-weight: 700; font-size: 1.1rem; }}
.stage-note {{ background: {NIGHT}; color: {MUTED}; border-left: 1px solid {LINE};
    border-right: 1px solid {LINE}; padding: 0 16px 8px 16px; font-size: 0.82rem; }}

.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ background: transparent; padding: 8px 14px; }}
.stTabs [data-baseweb="tab"] p {{ color: {MUTED}; font-weight: 600; font-size: 0.95rem; }}
.stTabs [aria-selected="true"] p {{ color: {SAFFRON}; }}
</style>
"""


def inject_css(st):
    """Put the style into the page."""
    st.markdown(CSS, unsafe_allow_html=True)
