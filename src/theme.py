"""Colours and the page style of the dashboard."""

# Colour names used in the charts and in the page style
PAPER = "#F3F5FA"
CARD = "#FFFFFF"
INK = "#0F1B3D"
MUTED = "#5B6785"
HAIR = "#DCE2EF"
NIGHT = "#0A1228"
SAFFRON = "#F29A0E"
GLOW = "#FFB02E"
GREEN = "#1B9E6B"
RED = "#D64550"
BLUE = "#2F5BEA"
TEAL = "#14A3A8"
BERRY = "#B5446E"
SLATE = "#7A8CC2"

# Colours for charts that need many categories
CATEGORY_COLORS = [BLUE, SAFFRON, TEAL, BERRY, SLATE, GREEN, "#C9A227", INK]

FONT_STACK = "Public Sans, Segoe UI, Helvetica, Arial, sans-serif"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Public+Sans:wght@400;500;600&display=swap');

html, body, [class*="css"] {{ font-family: {FONT_STACK}; }}
.stApp {{ background: {PAPER}; }}
.block-container {{ padding-top: 1.4rem; max-width: 1450px; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* sidebar control panel */
section[data-testid="stSidebar"] {{ background: {INK}; }}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] label p {{ color: #C9D3EE; font-size: 0.82rem; }}
.panel-title {{ font-family: 'Bricolage Grotesque', {FONT_STACK}; font-weight: 700;
    font-size: 1.35rem; color: #FFFFFF; margin: 0 0 2px 0; }}
.panel-sub {{ color: #9FB0D6; font-size: 0.82rem; margin-bottom: 14px; }}

/* page heading */
.page-title {{ font-family: 'Bricolage Grotesque', {FONT_STACK}; font-weight: 700;
    font-size: 2.35rem; line-height: 1.1; color: {INK}; margin: 0; }}
.page-sub {{ color: {MUTED}; margin: 6px 0 14px 0; font-size: 1rem; }}
.story {{ background: {CARD}; border: 1px solid {HAIR}; border-radius: 10px;
    padding: 12px 16px; color: {INK}; font-size: 1.02rem; margin-bottom: 14px; }}

/* kpi tiles */
.kpi {{ background: {CARD}; border: 1px solid {HAIR}; border-radius: 10px; padding: 12px 14px; }}
.kpi-label {{ color: {MUTED}; font-size: 0.8rem; }}
.kpi-value {{ font-family: 'Bricolage Grotesque', {FONT_STACK}; font-weight: 700;
    font-size: 1.65rem; color: {INK}; line-height: 1.2; }}
.kpi-delta {{ font-size: 0.82rem; font-weight: 600; }}
.up {{ color: {GREEN}; }}
.down {{ color: {RED}; }}
.flat {{ color: {MUTED}; }}

/* the dark map stage */
.stage-head {{ background: {NIGHT}; color: #E7ECFA; border-radius: 10px 10px 0 0;
    padding: 10px 16px 0 16px; font-family: 'Bricolage Grotesque', {FONT_STACK};
    font-weight: 500; font-size: 1.05rem; }}
.stage-note {{ background: {NIGHT}; color: #8FA0CC; padding: 0 16px 8px 16px;
    font-size: 0.8rem; border-radius: 0 0 0 0; }}

.chart-title {{ font-family: 'Bricolage Grotesque', {FONT_STACK}; font-weight: 700;
    font-size: 1.08rem; color: {INK}; margin: 10px 0 0 0; }}
.chart-note {{ color: {MUTED}; font-size: 0.85rem; margin-bottom: 4px; }}

.stTabs [data-baseweb="tab"] {{ font-weight: 600; }}
</style>
"""


def inject_css(st):
    """Put the style into the page."""
    st.markdown(CSS, unsafe_allow_html=True)
