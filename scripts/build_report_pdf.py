"""Step 4 of the project: write the full project report as a PDF with reportlab."""

import os
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.append(str(Path(__file__).resolve().parent.parent))

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

from src import boundaries, insights, metrics, settings
from src.geo import pretty_state
from src.data_loader import load_tables

# Fonts that can print the rupee sign
FONT_DIR = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("Body", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Body-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Body-Italic", str(FONT_DIR / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("Mono", str(FONT_DIR / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic",
                              boldItalic="Body-Bold")

INK = colors.HexColor("#0F1B3D")
SAFFRON = colors.HexColor("#F29A0E")
HAIR = colors.HexColor("#DCE2EF")
MUTED = colors.HexColor("#5B6785")

# Text styles
BODY = ParagraphStyle("Body", fontName="Body", fontSize=10, leading=15, textColor=INK, spaceAfter=6)
H1 = ParagraphStyle("H1", parent=BODY, fontName="Body-Bold", fontSize=17, leading=22, spaceBefore=4,
                    spaceAfter=10, textColor=INK)
H2 = ParagraphStyle("H2", parent=BODY, fontName="Body-Bold", fontSize=12, leading=16, spaceBefore=10,
                    spaceAfter=4, textColor=colors.HexColor("#2F5BEA"), keepWithNext=1)
TOC_TITLE = ParagraphStyle("TocTitle", parent=H1)
CAPTION = ParagraphStyle("Caption", parent=BODY, fontSize=8.5, leading=11, textColor=MUTED,
                         alignment=TA_CENTER, spaceAfter=10)
CELL = ParagraphStyle("Cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
CELL_HEAD = ParagraphStyle("CellHead", parent=CELL, fontName="Body-Bold", textColor=colors.white)
BULLET = ParagraphStyle("Bullet", parent=BODY, leftIndent=14, bulletIndent=2, spaceAfter=3)
NOTE = ParagraphStyle("Note", parent=BODY, fontSize=9.5, backColor=colors.HexColor("#FFF6E3"),
                      borderPadding=6, spaceBefore=4, spaceAfter=10)

story = []
figure_count = [0]


def p(text, style=BODY):
    story.append(Paragraph(text, style))


def h1(text):
    story.append(Paragraph(text, H1))


def h2(text):
    story.append(Paragraph(text, H2))


def bullets(items):
    for item in items:
        story.append(Paragraph(item, BULLET, bulletText="\u2022"))
    story.append(Spacer(1, 4))


def note(text):
    story.append(Paragraph(text, NOTE))


def figure(name, caption, width_cm=15.5):
    """Add a picture with a numbered caption."""
    path = settings.IMAGE_DIR / name
    image = Image(str(path))
    ratio = image.imageHeight / image.imageWidth
    image.drawWidth = width_cm * cm
    image.drawHeight = width_cm * cm * ratio
    figure_count[0] += 1
    parts = [image, Paragraph(f"Figure {figure_count[0]}. {caption}", CAPTION)]

    # Keep a heading that comes just before the picture on the same page
    if story and isinstance(story[-1], Paragraph) and story[-1].style.name == "H2":
        parts.insert(0, story.pop())
    story.append(KeepTogether(parts))


def table(rows, widths, header=True):
    """Add a table. Cells are turned into wrapped paragraphs."""
    data = []
    for i, row in enumerate(rows):
        style = CELL_HEAD if (header and i == 0) else CELL
        data.append([Paragraph(str(cell), style) for cell in row])
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    commands = [("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, HAIR),
                ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), INK))
        for r in range(2, len(rows), 2):
            commands.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F3F5FA")))
    t.setStyle(TableStyle(commands))
    story.append(t)
    story.append(Spacer(1, 10))


# Number helpers for the text
def lc(v):
    return f"Rs {v / 1e12:,.2f} lakh crore"


def cr(v):
    return f"{v / 1e7:,.1f} crore"


def pc(v):
    return f"{v:.1f}%"


class Report(BaseDocTemplate):
    """Document with a footer and a table of contents."""

    def __init__(self, filename):
        super().__init__(filename, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                         topMargin=2.2 * cm, bottomMargin=2.2 * cm,
                         title="PhonePe Pulse Data Visualization and Exploration",
                         author="Akshita Chauhan")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="main")
        self.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=self.footer)])

    def footer(self, canvas, doc):
        if doc.page == 1:
            return
        canvas.setFont("Body", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(self.leftMargin, 1.2 * cm, "PhonePe Pulse project report by Akshita Chauhan")
        canvas.drawRightString(A4[0] - self.rightMargin, 1.2 * cm, f"Page {doc.page}")

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "H1":
            self.notify("TOCEntry", (0, flowable.getPlainText(), self.page))


def folder_tree(root):
    """Text picture of the project folders."""
    lines = [root.name + "/"]
    skip = {"__pycache__", ".pytest_cache"}

    def walk(folder, prefix):
        items = sorted([i for i in folder.iterdir() if i.name not in skip],
                       key=lambda i: (i.is_file(), i.name))
        for n, item in enumerate(items):
            last = n == len(items) - 1
            lines.append(prefix + ("`-- " if last else "|-- ") + item.name + ("/" if item.is_dir() else ""))
            if item.is_dir() and item.name != "images":
                walk(item, prefix + ("    " if last else "|   "))
    walk(root, "")
    return "\n".join(lines)


def main():
    tables = load_tables()
    nat = insights.national_story(tables)
    pay = insights.payment_story(tables)
    st = insights.state_story(tables)
    us = insights.user_story(tables)
    dist = insights.district_story(tables)
    season = insights.quarter_pattern(tables)
    yt, qt = nat["yearly"], nat["quarterly"]
    y18, y22 = yt.iloc[0], yt.iloc[-1]
    cagr = nat["cagr"]

    # Facts used in the text
    merchant = pay["trend"][pay["trend"]["trans_type"] == "Merchant payments"].set_index("year")
    mix22 = pay["mix_last"].set_index("trans_type")
    state22 = st["now"].set_index("state")
    top_state, second_state = st["now"].iloc[0], st["now"].iloc[1]
    q3_20 = qt.loc[qt["period"] == "2020 Q3", "amount_qoq"].iloc[0]
    fall = nat["falls"].iloc[0]
    running = st["now"]["amount_share"].cumsum()
    states_half = int((running < 50).sum() + 1)
    states_eighty = int((running < 80).sum() + 1)
    all_districts = metrics.district_table(tables, 2022, None).sort_values("amount", ascending=False)
    district_share = all_districts["amount"].cumsum() / all_districts["amount"].sum() * 100
    top10_district_share = district_share.iloc[9]
    districts_half = int((district_share < 50).sum() + 1)
    big_users = us["users_now"].head(10).sort_values("trans_per_user")
    low_eng = big_users.iloc[0]
    target_tpu = 25
    extra_tx = low_eng["users"] * max(target_tpu - low_eng["trans_per_user"], 0)
    mer_by_state = []
    for key in st["now"].head(10)["states"].tolist():
        mix = metrics.payment_mix(tables, 2022, None, key).set_index("trans_type")
        mer_by_state.append((mix.loc["Merchant payments", "amount_share"], key))
    mer_by_state.sort()
    low_mer = [(pretty_state(k), v) for v, k in mer_by_state[:3]]
    b_first = us["brands_first"].set_index("brand")["share"]
    b_last = us["brands_last"].set_index("brand")["share"]
    top4_last = us["brands_last"].head(4)["share"].sum()
    hyd = dist["money"].iloc[0]
    blr = dist["users"].iloc[0]
    growth_big = st["growth_big"].head(3)
    avg_sorted = st["now"].sort_values("avg_value", ascending=False)
    has_borders = boundaries.load_rings() is not None
    users_top3 = us["users_now"].head(3)

    # Cover page
    story.append(Spacer(1, 3.5 * cm))
    story.append(Paragraph("PhonePe Pulse", ParagraphStyle("c1", parent=BODY, fontName="Body-Bold",
                           fontSize=34, leading=40, textColor=INK)))
    story.append(Paragraph("Data Visualization and Exploration", ParagraphStyle(
        "c2", parent=BODY, fontName="Body-Bold", fontSize=20, leading=26, textColor=SAFFRON)))
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("A study of digital payments in India from 2018 to 2022, with an interactive "
                           "Streamlit dashboard, KPIs, growth rates and business insights.",
                           ParagraphStyle("c3", parent=BODY, fontSize=12, leading=18, textColor=MUTED)))
    story.append(Spacer(1, 2.5 * cm))
    table([["Domain", "Fintech"],
           ["Technologies", "Python, pandas, Streamlit, Plotly"],
           ["Data period", "2018 Q1 to 2022 Q4 (20 quarters)"],
           ["Made by", "Akshita Chauhan"],
           ["Course", "B.E. Information Technology, final semester"],
           ["College", "Shree Swaminarayan Institute of Technology, Gandhinagar (GTU)"],
           ["Month", "November 2026"]], [4, 11.5], header=False)
    story.append(PageBreak())

    # Contents
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("toc0", parent=BODY, fontSize=11, leading=18)]
    story.append(Paragraph("Contents", TOC_TITLE))
    story.append(toc)
    story.append(PageBreak())

    # Summary
    h1("Summary of Findings")
    p("This report studies PhonePe Pulse data for 36 states and union territories and 732 districts. "
      "These are the main results.")
    bullets([
        f"<b>Very fast growth.</b> Money moved grew from {lc(y18['amount'])} in 2018 to {lc(y22['amount'])} in 2022, "
        f"about {y22['amount'] / y18['amount']:.0f} times more. The compound growth was {pc(cagr['amount'])} per year.",
        f"<b>Growth is cooling.</b> Yearly growth of money moved fell from {yt['amount_yoy'].iloc[1]:.0f}% in 2019 to "
        f"{yt['amount_yoy'].iloc[4]:.0f}% in 2022. It is still very high.",
        f"<b>Shops are now the main use.</b> Merchant payments are {pc(mix22.loc['Merchant payments', 'count_share'])} of all "
        f"transactions, up from {pc(merchant.loc[2018, 'count_share'])} in 2018. The average payment fell to Rs {y22['avg_value']:,.0f}.",
        f"<b>Money sits in a few places.</b> {states_half} states carry half of the money and {states_eighty} states carry 80%. "
        f"The top 10 districts alone carry {pc(top10_district_share)}.",
        f"<b>Users are far more active.</b> Transactions per registered user in a quarter rose from "
        f"{qt['trans_per_user'].iloc[0]:.1f} to {qt['trans_per_user'].iloc[-1]:.1f}.",
        f"<b>Only one fall in five years.</b> Money moved fell {abs(fall['amount_qoq']):.1f}% in 2020 Q2 during the lockdown "
        f"and then grew {q3_20:.0f}% in the next quarter.",
        f"<b>Clear chances for a business.</b> Raise merchant payments in weak states, raise activity of existing users "
        f"in {low_eng['state']}, and watch the fast growing states {growth_big.iloc[0]['state']}, "
        f"{growth_big.iloc[1]['state']} and {growth_big.iloc[2]['state']}."])
    story.append(PageBreak())

    # Chapter 1
    h1("1. Introduction")
    h2("1.1 About the project")
    p("PhonePe is a popular app in India for digital payments. People use it to send money to friends, to pay "
      "shops, and to pay bills and recharges. PhonePe shares data about this in a public project called PhonePe "
      "Pulse. The data tells how many payments were made, how much money moved and how many people registered. "
      "It is given by state, by district and by quarter of the year.")
    p("The raw tables are big and hard to read. In this project I used the cleaned csv files, checked them, merged "
      "them and built an interactive dashboard with a map of India. I also studied the data to find the trends, "
      "patterns and changes that matter for a payments business.")
    h2("1.2 Problem statement and objectives")
    p("The goal is to process the PhonePe Pulse data and show it in a user friendly way, so that anyone can find "
      "useful facts about digital payments in India. The objectives are:")
    bullets(["Merge and check the six csv files so that the numbers can be trusted.",
             "Build a dashboard with a map of India, borders of the states and at least ten dropdown options.",
             "Show KPIs and growth rates: year on year, quarter on quarter and compound growth.",
             "Show the top users and the top transactions with different plots.",
             "Explain the insights clearly for a mentor and for a business customer."])
    h2("1.3 The dashboard at a glance")
    p("The dashboard is built with Python, pandas, Streamlit and Plotly. It has a dark theme so that every text and "
      "chart is easy to read. The page opens with the project heading, a one line story and six KPI cards with "
      "small trend lines. Below it is the India map with the state borders. The map fills each state by the chosen "
      "metric. A ranking chart sits next to it.")
    p("Twelve dropdowns in the control panel change every chart: year, quarter, comparison year, growth view, state, "
      "district, metric, payment type, mobile brand, number of items shown, ranking order and map labels. "
      "More than 30 charts are grouped in six tabs: Overview, Growth and trends, Payment types, Geography and "
      "districts, Users and devices, and Data and notes.")
    story.append(PageBreak())

    # Chapter 2
    h1("2. Data and Preparation")
    h2("2.1 The six files")
    rows = [["File", "Rows", "What it tells us"]]
    info = {"aggregated_transaction": "Payments of each state split by payment type.",
            "aggregated_user": "Registered users of each state split by phone brand.",
            "map_transaction": "Payments of each district.",
            "map_user": "Registered users of each district.",
            "top_transaction": "The top districts of each state by payments.",
            "top_user": "The top districts of each state by registered users."}
    for name in settings.TABLE_NAMES:
        rows.append([name, f"{len(tables[name]):,}", info[name]])
    table(rows, [4.6, 1.8, 9.6])
    p("The data covers 36 states and union territories, 732 state and district pairs, 20 quarters from 2018 Q1 to "
      "2022 Q4, 5 payment types and 20 phone brands. All amounts are in rupees. Two merged tables were made: a "
      "state table with 720 rows and a district table with 14,636 rows.")
    figure("fig02_data_files.png", "How the six files are used. Two merged tables are made. The top files and the "
           "brand file are read directly.", 14.5)
    h2("2.2 Data checks")
    table([["Check", "Result"],
           ["Missing values and duplicate rows", "None in all six files."],
           ["Aggregated file against map file", "Same total amount. The difference is almost zero."],
           ["Brand users against registered users", "They add up exactly in every quarter."],
           ["Is registered users a running total?", "Yes. It rises every quarter, so users are never added across quarters. A year shows its last quarter."],
           ["Brand data after 2022 Q1", "No rows. Brand views use 2022 Q1 at most."],
           ["District names in the top files", "20 rows in each top file are spelled differently from the map files. The top files are used only for top lists."]],
          [5.5, 10.5])
    note("Why the running total matters: adding the four quarters of a year would make the number of users about "
         "2.5 times too big.")
    h2("2.3 Measures used")
    p("Money moved means the rupee value of payments. Lakh is 1,00,000 and crore is 1,00,00,000. These are the "
      "measures used in the dashboard and in this report.")
    table([["Measure", "Formula", "Example from the data"],
           ["Average payment", "amount divided by transactions", f"2022: Rs {y22['avg_value']:,.0f}"],
           ["Money per user", "amount divided by registered users", f"2022: Rs {y22['amount_per_user']:,.0f}"],
           ["Transactions per user", "transactions divided by registered users (engagement)", f"2022: {y22['trans_per_user']:.1f}"],
           ["Share of India", "state value divided by India total, times 100", f"{top_state['state']} 2022: {pc(top_state['amount_share'])}"],
           ["Year on year growth (YoY)", "(this year minus last year) divided by last year, times 100", f"Money 2022 against 2021: {pc(y22['amount_yoy'])}"],
           ["Quarter on quarter growth (QoQ)", "(this quarter minus last quarter) divided by last quarter, times 100", f"2020 Q3 against 2020 Q2: {pc(q3_20)}"],
           ["Compound growth (CAGR)", "((end divided by start) to the power 1 over years, minus 1) times 100", f"Money 2018 to 2022: {pc(cagr['amount'])} per year"]],
          [4, 7, 5])
    story.append(PageBreak())

    # Chapter 3
    h1("3. Insights from the Analysis")
    p("Each insight has a picture, then what I found, then what it means for the business.")
    h2("3.1 The big picture: very fast growth")
    figure("fig04_national_growth.png", "Money moved on PhonePe in every quarter.", 14)
    p(f"<b>What I found.</b> In 2018 the money moved was {lc(y18['amount'])}. In 2022 it was {lc(y22['amount'])}, about "
      f"{y22['amount'] / y18['amount']:.1f} times more. Transactions grew from {cr(y18['trans_counts'])} to {cr(y22['trans_counts'])} "
      f"({y22['trans_counts'] / y18['trans_counts']:.1f} times). Registered users grew from {cr(y18['users'])} to {cr(y22['users'])} "
      f"({y22['users'] / y18['users']:.1f} times).")
    p("<b>What it means.</b> Money and payments grew much faster than users. Each user is paying more often, not only "
      "more users have joined.")
    h2("3.2 Growth is slowing but still strong")
    figure("fig05_yoy_growth.png", "Year on year growth of money moved, transactions and registered users.", 14)
    p(f"<b>What I found.</b> Yearly growth of money moved went down: {yt['amount_yoy'].iloc[1]:.0f}%, {yt['amount_yoy'].iloc[2]:.0f}%, "
      f"{yt['amount_yoy'].iloc[3]:.0f}% and {yt['amount_yoy'].iloc[4]:.0f}%. The compound growth from 2018 to 2022 was {pc(cagr['amount'])} per year "
      f"for money, {pc(cagr['trans_counts'])} for transactions and {pc(cagr['users'])} for users. User growth fell from "
      f"{yt['user_yoy'].iloc[1]:.0f}% to {yt['user_yoy'].iloc[4]:.0f}%.")
    p("<b>What it means.</b> A small base grows fast. As numbers get big the same gain looks smaller in percent. The "
      "business is moving from getting new users to keeping users active.")
    h2("3.3 The lockdown quarter")
    p(f"<b>What I found.</b> Out of 19 quarter changes only one was a fall. It was 2020 Q2, when money moved fell by "
      f"{abs(fall['amount_qoq']):.1f}%. This was the Covid lockdown. In the next quarter it grew by {q3_20:.1f}%.")
    p("<b>What it means.</b> Digital payments stayed strong in a very hard time. The fall was small and the recovery was big.")
    h2("3.4 Quarter pattern")
    figure("fig17_heatmap.png", "Money moved (lakh crore rupees) in each quarter of each year.", 11)
    p(f"<b>What I found.</b> On average, growth over the previous quarter was {season.loc[1]:.1f}% in Q1, {season.loc[2]:.1f}% in Q2, "
      f"{season.loc[3]:.1f}% in Q3 and {season.loc[4]:.1f}% in Q4. Q3 and Q4 gave the biggest jumps.")
    p("<b>What it means.</b> The festival months seem to bring more payments. A business can plan offers and system "
      "capacity before Q3. Five years is a short time, so this is a hint and not a proof.")
    h2("3.5 What people pay for")
    figure("fig06_payment_types.png", "Share of each payment type in 2018 and 2022.", 15)
    p(f"<b>What I found.</b> Peer to peer payments were {pc(pay['first'].loc['Peer-to-peer payments', 'amount_share'])} of the money "
      f"in 2018 and {pc(pay['last'].loc['Peer-to-peer payments', 'amount_share'])} in 2022. Merchant payments grew from "
      f"{pc(pay['first'].loc['Merchant payments', 'amount_share'])} to {pc(pay['last'].loc['Merchant payments', 'amount_share'])} of the money. "
      f"By number of transactions merchant payments are now {pc(pay['last'].loc['Merchant payments', 'count_share'])}, the biggest group. "
      f"Recharge and bill payments fell from {pc(pay['first'].loc['Recharge & bill payments', 'count_share'])} of transactions to "
      f"{pc(pay['last'].loc['Recharge & bill payments', 'count_share'])}.")
    p("<b>What it means.</b> The app began as a way to send money to people and to recharge phones. Now most payments "
      "are at shops, which is a strong sign of daily use.")
    h2("3.6 Average payment size")
    figure("fig07_average_payment.png", "Average payment size and the share of merchant payments.", 14)
    p(f"<b>What I found.</b> The average payment was Rs {y18['avg_value']:,.0f} in 2018, rose to Rs {yt['avg_value'].iloc[2]:,.0f} in 2020 "
      f"and came down to Rs {y22['avg_value']:,.0f} in 2022. At the same time the merchant share of transactions rose from "
      f"{pc(merchant.loc[2018, 'count_share'])} to {pc(merchant.loc[2022, 'count_share'])}. A peer to peer payment is on average "
      f"Rs {mix22.loc['Peer-to-peer payments', 'avg_value']:,.0f} and a merchant payment is Rs {mix22.loc['Merchant payments', 'avg_value']:,.0f}. "
      f"By state, the highest average payment is in {avg_sorted.iloc[0]['state']} (Rs {avg_sorted.iloc[0]['avg_value']:,.0f}) and the lowest "
      f"among the larger states is in {state22.loc['Maharashtra'].name} (Rs {state22.loc['Maharashtra', 'avg_value']:,.0f}).")
    p("<b>What it means.</b> A lower average is not bad. It shows the app is used for small daily payments at shops.")
    story.append(PageBreak())
    h2("3.7 Where the money moves: the states")
    figure("fig08_map_money.png", "Map of money moved in 2022. Brighter means more." if has_borders else
           "Bubble map of money moved in 2022. Bigger and brighter means more.", 11.5)
    figure("fig09_top_states.png", "Top 10 states by money moved in 2022.", 13.5)
    p(f"<b>What I found.</b> {top_state['state']} is first with {pc(top_state['amount_share'])} of all money moved and "
      f"{second_state['state']} is second with {pc(second_state['amount_share'])}. {second_state['state']} has more registered users "
      f"({cr(second_state['users'])}) than Telangana ({cr(state22.loc['Telangana', 'users'])}) but Telangana moves more money, and "
      f"its average payment is higher (Rs {state22.loc['Telangana', 'avg_value']:,.0f} against Rs {second_state['avg_value']:,.0f}).")
    p("<b>What it means.</b> The number of users alone does not decide the money. How active the users are and how big "
      "their payments are also decide it.")
    h2("3.8 A few states carry most of the money")
    figure("fig18_pareto.png", "Money moved by state in 2022 and the running share of India.", 14)
    p(f"<b>What I found.</b> {states_half} states carry half of all money moved and {states_eighty} states carry 80%. The five biggest "
      f"states held {pc(st['top5_first'])} in 2018 and {pc(st['top5_now'])} in 2022, so their share went up.")
    p("<b>What it means.</b> Growth is led by a few strong states. This is a chance because they are big markets and a "
      "risk because the business depends on them.")
    h2("3.9 Which states are growing fastest")
    figure("fig11_state_growth.png", "Compound yearly growth of money moved from 2019 to 2022 for the bigger states.", 13.5)
    p(f"<b>What I found.</b> Among the bigger states the fastest growth is in {growth_big.iloc[0]['state']} "
      f"({growth_big.iloc[0]['cagr_pct']:.0f}% per year), {growth_big.iloc[1]['state']} ({growth_big.iloc[1]['cagr_pct']:.0f}%) and "
      f"{growth_big.iloc[2]['state']} ({growth_big.iloc[2]['cagr_pct']:.0f}%). Very small places such as Andaman and Nicobar Islands "
      "show even higher growth but they start from a tiny base, so I did not call them leaders.")
    p("<b>What it means.</b> Strong growth in large states like Madhya Pradesh, Bihar and Rajasthan shows that digital "
      "payments are spreading beyond the first big cities.")
    h2("3.10 Users and how active they are")
    figure("fig12_map_users.png", "Map of registered users in 2022 Q4.", 11.5)
    figure("fig13_engagement.png", "Transactions per registered user over time and by state.", 15.5)
    p(f"<b>What I found.</b> The most registered users are in {users_top3.iloc[0]['state']} ({cr(users_top3.iloc[0]['users'])}), "
      f"{users_top3.iloc[1]['state']} ({cr(users_top3.iloc[1]['users'])}) and {users_top3.iloc[2]['state']} ({cr(users_top3.iloc[2]['users'])}). "
      f"Transactions per registered user in one quarter rose from {qt['trans_per_user'].iloc[0]:.1f} in 2018 Q1 to "
      f"{qt['trans_per_user'].iloc[-1]:.1f} in 2022 Q4. {low_eng['state']} has many users ({cr(low_eng['users'])}) but only "
      f"{low_eng['trans_per_user']:.1f} transactions per user in 2022 Q4.")
    figure("fig19_engagement_spread.png", "Transactions per user of the 36 states in each year.", 11)
    p("<b>What it means.</b> Users use the app much more often than before, but states differ a lot. States with many "
      "users and low activity are the best places to grow without needing new users.")
    figure("fig16_users_vs_money.png", "Registered users against money moved for every state (log scale).", 12)
    p("States with more users generally move more money. Some states sit above the trend, like Telangana, and some below it. "
      "The gap shows the difference in activity.")
    h2("3.11 Phone brands")
    figure("fig14_brands.png", "Share of registered users by phone brand in 2018 Q1 and 2022 Q1.", 14)
    p(f"<b>What I found.</b> Xiaomi stayed first but fell from {pc(b_first['Xiaomi'])} to {pc(b_last['Xiaomi'])}. Vivo rose from "
      f"{pc(b_first['Vivo'])} to {pc(b_last['Vivo'])}, Oppo from {pc(b_first['Oppo'])} to {pc(b_last['Oppo'])} and Realme from "
      f"{pc(b_first['Realme'])} to {pc(b_last['Realme'])}. Samsung fell from {pc(b_first['Samsung'])} to {pc(b_last['Samsung'])}. Apple is small at "
      f"{pc(b_last['Apple'])}. The top four brands hold {pc(top4_last)} of users in 2022 Q1.")
    p("<b>What it means.</b> The user base is mostly on affordable Android phones, so the app must work well on them. "
      "Brand data stops at 2022 Q1, so newer changes cannot be seen.")
    h2("3.12 Districts")
    figure("fig15_districts.png", "Top 10 districts by money moved in 2022 and by registered users in 2022 Q4.", 15.5)
    p(f"<b>What I found.</b> {hyd['district_name']} in {hyd['state']} moved {lc(hyd['amount'])} in 2022, which is "
      f"{hyd['amount'] / state22.loc['Telangana', 'amount'] * 100:.0f}% of the whole of Telangana. {blr['district_name']} has the most registered "
      f"users ({cr(blr['users'])}). The top 10 districts carry {pc(top10_district_share)} of India's money and {districts_half} districts "
      f"carry half of it.")
    p("<b>What it means.</b> Big city districts do most of the work in their state. The many smaller districts have room to grow.")
    story.append(PageBreak())

    # Chapter 4
    h1("4. KPI Summary and Advice for a Business")
    h2("4.1 KPI summary for 2022")
    table([["KPI", "Value", "What it tells us"],
           ["Money moved (size of activity)", lc(y22["amount"]), f"{pc(y22['amount_yoy'])} more than 2021"],
           ["Transactions (volume)", cr(y22["trans_counts"]), f"{pc(y22['count_yoy'])} more than 2021"],
           ["Registered users", cr(y22["users"]), f"{pc(y22['user_yoy'])} more than the end of 2021"],
           ["Average payment", f"Rs {y22['avg_value']:,.0f}", "Lower than the peak in 2020"],
           ["Transactions per user (engagement)", f"{y22['trans_per_user']:.1f} in the year", f"Was {y18['trans_per_user']:.1f} in 2018"],
           ["Money per user", f"Rs {y22['amount_per_user']:,.0f}", f"Was Rs {y18['amount_per_user']:,.0f} in 2018"],
           ["Compound growth of money, 2018 to 2022", pc(cagr["amount"]), "per year"],
           ["Share of top 5 states", pc(st["top5_now"]), f"Was {pc(st['top5_first'])} in 2018"],
           ["Merchant share of transactions", pc(mix22.loc["Merchant payments", "count_share"]), "The biggest payment type by count"]],
          [5.8, 4.2, 6])
    h2("4.2 Advice")
    p("Each point below comes from an insight above and has a number that can be tracked.")
    table([["Advice", "Reason from the data", "How to measure it"],
           ["1. Grow merchant payments in states where they are weak",
            f"Merchant payments are {pc(mix22.loc['Merchant payments', 'amount_share'])} of the money in India, but among the ten biggest states "
            f"the lowest shares are in {low_mer[0][0]} ({low_mer[0][1]:.1f}%), {low_mer[1][0]} ({low_mer[1][1]:.1f}%) and {low_mer[2][0]} ({low_mer[2][1]:.1f}%).",
            "Merchant share of money in those states."],
           [f"2. Make existing users in {low_eng['state']} more active",
            f"{low_eng['state']} has {cr(low_eng['users'])} users but only {low_eng['trans_per_user']:.1f} transactions per user in 2022 Q4.",
            f"Transactions per user. Reaching {target_tpu} would add about {cr(extra_tx)} transactions a quarter."],
           ["3. Watch fast growing mid size states early",
            f"{growth_big.iloc[0]['state']}, {growth_big.iloc[1]['state']} and {growth_big.iloc[2]['state']} grew above 130% a year.",
            "Quarter on quarter growth and share of India."],
           ["4. Reduce the risk of depending on a few states",
            f"{states_half} states carry half of the money and the top 5 went from {pc(st['top5_first'])} to {pc(st['top5_now'])}.",
            "Share of the top 5 states."],
           ["5. Plan offers and servers before Q3",
            f"Average growth over the previous quarter is highest in Q3 ({season.loc[3]:.1f}%) and Q4 ({season.loc[4]:.1f}%).",
            "Growth in Q3 and Q4 against the year trend."],
           ["6. Work closely with the top Android brands",
            f"Xiaomi, Vivo, Samsung and Oppo hold {pc(top4_last)} of users.",
            "App performance and installs on these brands."]],
          [4.3, 7.2, 4.5])
    story.append(PageBreak())

    # Chapter 5
    h1("5. Assumptions and Limitations")
    table([["Point", "What it means for the results"],
           ["Amounts are taken as rupees", "The files do not state the unit. I assumed rupees, as in the PhonePe Pulse repository."],
           ["Money moved is not revenue", "PhonePe earns only a small part of the money that passes through it. Money moved shows the size of activity, not income."],
           ["Engagement is a proxy", "The files have no app opens or active users. I used transactions per registered user."],
           ["Registered users is a running total", "It includes people who may not use the app now, so transactions per user can look low."],
           ["No population or income data", "States cannot be compared per person of the population."],
           ["Data ends in 2022 and brand data in 2022 Q1", "Findings describe 2018 to 2022 and may not match today."],
           ["Small starting numbers", "Percent growth is very high for small states. I used the bigger states to name fast growers."],
           ["Data is used as given", "I cannot check how PhonePe linked a payment to a state, so a state may look stronger or weaker than real activity."],
           ["Map borders", "Borders come from a public geojson file and are simplified to keep the file small. They are used only for display." if has_borders else
            "Borders come from a public geojson file and are simplified to keep the file small. This copy of the report shows bubbles because the file was not available when it was built."],
           ["Correlation is not cause", "When I link a pattern to festivals or the lockdown it is my reading. The data alone does not prove it."]],
          [4.8, 11.2])

    # Chapter 6
    h1("6. Security, Performance and Deployment")
    bullets(["The data has only totals by state and district. There are no names or personal details.",
             "The dashboard only reads files. It has no login, no password and does not write anything.",
             "The csv files are small, and the data is read once and cached, so every dropdown change is fast.",
             "The project can be put on GitHub and deployed on Streamlit Community Cloud with app.py as the main file.",
             "For real business use the csv files can be replaced by a database that refreshes every quarter, with a check "
             "for missing values and duplicates before new data is shown."])

    # Chapter 7
    h1("7. Conclusion")
    p(f"In this project I turned six csv files into one working dashboard and a full study. Digital payments on PhonePe grew "
      f"very fast from 2018 to 2022: money moved grew about {y22['amount'] / y18['amount']:.0f} times. Payments moved from person to "
      f"person towards shop payments. A few big states and districts lead, and users became much more active. Growth is slowing "
      f"in percent but it is still large.")
    p("The main lessons are to check data before use, because a running total like registered users can make a number "
      "several times wrong, and to state clearly what the data can and cannot tell.")

    doc = Report(str(settings.REPORT_DIR / "PhonePe_Pulse_Project_Report.pdf"))
    doc.multiBuild(story)
    print("report written")


if __name__ == "__main__":
    main()
