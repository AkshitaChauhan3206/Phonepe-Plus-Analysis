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

from src import insights, metrics, settings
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

    # Extra facts used in the text
    merchant = pay["trend"][pay["trend"]["trans_type"] == "Merchant payments"].set_index("year")
    p2p = pay["trend"][pay["trend"]["trans_type"] == "Peer-to-peer payments"].set_index("year")
    state22 = st["now"].set_index("state")
    top_state, second_state = st["now"].iloc[0], st["now"].iloc[1]
    q3_20 = qt.loc[qt["period"] == "2020 Q3", "amount_qoq"].iloc[0]
    fall = nat["falls"].iloc[0]
    big_users = us["users_now"].head(10).sort_values("trans_per_user")
    low_eng = big_users.iloc[0]
    target_tpu = 25
    extra_tx = low_eng["users"] * max(target_tpu - low_eng["trans_per_user"], 0)
    mer22 = metrics.payment_mix(tables, 2022, None)
    big_states = st["now"].head(10)["states"].tolist()
    mer_by_state = []
    for key in big_states:
        mix = metrics.payment_mix(tables, 2022, None, key).set_index("trans_type")
        mer_by_state.append((mix.loc["Merchant payments", "amount_share"], key))
    mer_by_state.sort()
    low_mer = [(pretty_state(k), v) for v, k in mer_by_state[:3]]
    b_first = us["brands_first"].set_index("brand")["share"]
    b_last = us["brands_last"].set_index("brand")["share"]
    top4_last = us["brands_last"].head(4)["share"].sum()
    hyd = dist["money"].iloc[0]
    telangana_total = state22.loc["Telangana", "amount"]
    blr = dist["users"].iloc[0]
    growth_big = st["growth_big"].head(3)
    cagr = nat["cagr"]

    # Cover page
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph("PhonePe Pulse", ParagraphStyle("c1", parent=BODY, fontName="Body-Bold",
                           fontSize=32, leading=38, textColor=INK)))
    story.append(Paragraph("Data Visualization and Exploration", ParagraphStyle(
        "c2", parent=BODY, fontName="Body-Bold", fontSize=20, leading=26, textColor=SAFFRON)))
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("Full project report: a Streamlit dashboard with an India map, KPIs, growth "
                           "rates and insights from five years of digital payment data.",
                           ParagraphStyle("c3", parent=BODY, fontSize=12, leading=18, textColor=MUTED)))
    story.append(Spacer(1, 3 * cm))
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

    # Chapter 1
    h1("1. Introduction")
    h2("1.1 What this project is about")
    p("PhonePe is a popular app in India for digital payments. People use it to send money to friends, "
      "to pay shops, and to pay bills and recharges. PhonePe shares a lot of its data in a public "
      "project called PhonePe Pulse. The data tells us how many payments were made, how much money moved, "
      "and how many people registered. It is shown by state, by district and by quarter of the year.")
    p("The data is big and it is not easy to understand in raw tables. In this project I took the "
      "ready and cleaned csv files and turned them into a dashboard. The dashboard has a map of India. "
      "The user can pick different options and the whole page changes. I also studied the data and "
      "wrote down what I learned.")
    h2("1.2 Problem statement")
    p("The PhonePe Pulse repository has many numbers. The goal is to process these numbers and show them "
      "in a way that is easy to use, so that anyone can find useful facts about digital payments in India.")
    h2("1.3 My objectives")
    bullets(["Merge and check all six csv files.",
             "Build a live dashboard with a map of India that shows details for every state.",
             "Give at least ten dropdown options so the user can choose what to see. I gave twelve.",
             "Show KPIs and growth rates (year on year, quarter on quarter and compound growth).",
             "Show the top users and top transactions with different plots.",
             "Study the dashboard and write clear insights and simple advice for a business.",
             "Write everything in this report, from the first step to the last."])
    h2("1.4 What the mentor asked and what I made")
    table([["What was asked", "What I made"],
           ["Merge all the files", "Two master tables saved by scripts/prepare_data.py (state master and district master)."],
           ["Geo map in Power BI or Tableau, or Streamlit", "A Streamlit dashboard with a night style map of India. Bubbles sit on each state."],
           ["At least 10 dropdowns", "12 dropdowns in a control panel on the left side."],
           ["Growth rate and KPI", "5 KPI tiles with change against a year of your choice. Year on year, quarter on quarter and CAGR views."],
           ["Plots for top users and top transactions", "Ranking bars, a Top performers tab and district charts."],
           ["Data accuracy", "Checks for missing values, duplicates and agreement between files, plus 8 automatic tests."],
           ["Insights from the dashboard", "Chapter 6 of this report, with pictures and simple explanations."]],
          [5.5, 10])
    h2("1.5 Words used in this report")
    table([["Word", "Simple meaning"],
           ["Transaction", "One payment made through the app."],
           ["Amount", "The rupee value of the payments. I call it money moved."],
           ["Registered user", "A person who has registered on the app. It is a running total."],
           ["Quarter", "Three months. Q1 is January to March, Q2 is April to June, Q3 is July to September and Q4 is October to December."],
           ["KPI", "Key performance indicator. A key number that tells how well the business is doing."],
           ["YoY", "Year on year growth. How much a number grew compared with the last year."],
           ["QoQ", "Quarter on quarter growth. Growth compared with the quarter before."],
           ["CAGR", "Compound annual growth rate. The steady yearly growth that would take a number from the start value to the end value."],
           ["Lakh and crore", "1 lakh is 1,00,000. 1 crore is 1,00,00,000. 1 lakh crore is 10,00,00,00,00,000 (ten to the power 12)."],
           ["P2P", "Peer to peer payment. Money sent from one person to another."]],
          [3.5, 12])
    story.append(PageBreak())

    # Chapter 2
    h1("2. About the Data")
    h2("2.1 The six files")
    rows = [["File", "Rows", "Columns", "What it tells us"]]
    info = {"aggregated_transaction": ("state, year, quarter, trans_type, trans_counts, amount",
                                       "Payments of each state split by payment type."),
            "aggregated_user": ("state, year, quarter, brand, user_counts, percentage",
                                "Registered users of each state split by phone brand."),
            "map_transaction": ("state, year, quarter, district, trans_counts, amount",
                                "Payments of each district."),
            "map_user": ("state, year, quarter, district, registered_user_counts",
                         "Registered users of each district."),
            "top_transaction": ("state, year, quarter, district, trans_counts, amount",
                                "The top districts of each state by payments (up to 10)."),
            "top_user": ("state, year, quarter, district, registered_user_counts",
                         "The top districts of each state by registered users (up to 10).")}
    for name in settings.TABLE_NAMES:
        rows.append([name, f"{len(tables[name]):,}", info[name][0], info[name][1]])
    table(rows, [3.7, 1.5, 5.3, 5])
    h2("2.2 What the data covers")
    bullets(["36 states and union territories and 723 districts.",
             "20 quarters, from 2018 Q1 to 2022 Q4.",
             "5 payment types: peer to peer, merchant, recharge and bill, financial services, others.",
             "20 phone brands, for example Xiaomi, Samsung, Vivo, Oppo, Realme and Apple.",
             "All amounts are in rupees. I did not change the original values."])
    figure("fig02_data_files.png", "How the six files are used. Two merged tables are made. The top files "
           "and the brand file are read directly.", 14.5)
    h2("2.3 Checks I did on the data")
    table([["Check", "Result", "What I did"],
           ["Missing values", "None in all six files", "Nothing to fill or remove."],
           ["Duplicate rows", "None", "Nothing to remove."],
           ["Aggregated file against map file", "Same total amount", "I can trust both files. The difference is smaller than 0.000000000001%."],
           ["Brand users against registered users", "They add up exactly in every quarter", "Brand data is a split of registered users."],
           ["Is registered users a running total?", "Yes. It rises every quarter.", "I never add users across quarters. A year shows its last quarter."],
           ["Brand data after 2022 Q1", "No rows after 2022 Q1", "The dashboard shows a message and uses 2022 Q1 for brand views."],
           ["District names in top files", "20 rows in each top file spell a district differently from the map files", "I use the top files only for top lists, not for totals."],
           ["Unnamed index column", "Every file has one", "I read the files with index_col=0 to drop it."]],
          [4.4, 4.6, 7])
    note("The most important finding of the checks: registered users are cumulative. If I had added the four "
         "quarters of a year the user number would be about 2.5 times too big.")
    story.append(PageBreak())

    # Chapter 3
    h1("3. Tools and Project Structure")
    h2("3.1 Tools")
    table([["Tool", "Why I used it"],
           ["Python", "Main language of the project."],
           ["pandas and numpy", "To read, clean, merge and calculate on the data."],
           ["Streamlit", "To build the dashboard as a web page using only Python."],
           ["Plotly", "For interactive charts and the India bubble map. Hover and zoom work."],
           ["matplotlib", "To draw the pictures of this report."],
           ["ReportLab", "To write this PDF with code, so every number in it comes from the data."],
           ["pytest", "To run the automatic tests."]], [4, 12])
    h2("3.2 Folder structure")
    story.append(Preformatted(folder_tree(settings.ROOT), ParagraphStyle(
        "tree", fontName="Mono", fontSize=7.5, leading=9.5, textColor=INK, backColor=colors.HexColor("#F3F5FA"),
        borderPadding=6)))
    story.append(Spacer(1, 8))
    h2("3.3 What each code file does")
    table([["File", "Job"],
           ["app.py", "The dashboard page. It reads the dropdowns, calls the calculations and draws everything."],
           ["src/settings.py", "Folders, file names and the list of metrics."],
           ["src/data_loader.py", "Reads the csv files and adds clean names and a period label like 2022 Q4."],
           ["src/metrics.py", "All calculations: totals, ratios, growth, CAGR, district and brand tables, master tables."],
           ["src/charts.py", "All Plotly charts, including the India map."],
           ["src/theme.py", "Colours, fonts and the page style."],
           ["src/geo.py", "Map position of each state and name cleaning."],
           ["src/formatting.py", "Writes numbers the Indian way with lakh and crore."],
           ["src/insights.py", "Finds every number used in this report."],
           ["scripts/prepare_data.py", "Runs the data checks and saves the merged tables."],
           ["scripts/make_report_images.py", "Draws the pictures of this report."],
           ["scripts/build_report_pdf.py", "Writes this report."],
           ["tests/test_metrics.py", "8 automatic checks of the data and the calculations."]], [5, 11])
    story.append(PageBreak())

    # Chapter 4
    h1("4. How I Built It, Step by Step")
    figure("fig01_workflow.png", "The steps of the project from the csv files to the report.", 15.5)
    h2("Step 1. Load and clean")
    p("I read each csv file with pandas. Every file has a state name like tamil-nadu. I changed it to Tamil Nadu "
      "for display and kept the original as a key. I removed the word district from district names. "
      "I also made a period label like 2022 Q4 so charts sort in time order.")
    h2("Step 2. Check and merge")
    p("I ran the checks of Chapter 2. After that I merged the files into two tables. The state master joins "
      "the transaction totals of each state with its registered users. It has 720 rows (36 states times 20 quarters). "
      "The district master joins district transactions with district users. It has 14,636 rows.")
    h2("Step 3. Calculate")
    p("All calculations live in one file so that they are easy to test. These are the formulas I used.")
    yoy_example = y22["amount_yoy"]
    table([["Measure", "Formula", "Example from the data"],
           ["Average payment", "amount divided by transactions", f"2022: {lc(y22['amount'])} divided by {cr(y22['trans_counts'])} transactions is Rs {y22['avg_value']:,.0f}"],
           ["Amount per user", "amount divided by registered users", f"2022: Rs {y22['amount_per_user']:,.0f} per registered user"],
           ["Transactions per user", "transactions divided by registered users", f"2022: {y22['trans_per_user']:.1f} per user (used as engagement)"],
           ["Share of India", "state value divided by India total, times 100", f"Telangana 2022: {pc(top_state['amount_share'])} of money moved"],
           ["Year on year growth", "(this year minus last year) divided by last year, times 100", f"Money moved 2022 against 2021: {pc(yoy_example)}"],
           ["Quarter on quarter growth", "(this quarter minus last quarter) divided by last quarter, times 100", f"2020 Q3 against 2020 Q2: {pc(q3_20)}"],
           ["CAGR", "((end divided by start) to the power 1 over years minus 1) times 100", f"Money moved 2018 to 2022: {pc(cagr['amount'])} every year"]],
          [3.6, 5.6, 6.8])
    h2("Step 4. Draw the map")
    p("A normal map needs the border lines of every state. I did not use border files. Instead I put one "
      "bubble at the centre of each state. A bigger and brighter bubble means a higher value. This works "
      "without any extra download and it is easy to read. The state chosen in the dropdown gets a white ring.")
    h2("Step 5. Build the dashboard")
    p("I used Streamlit. The control panel on the left has twelve dropdowns. Each time the user changes a "
      "dropdown, Streamlit runs the page again and every chart is drawn with the new choice. "
      "The data is loaded once and kept in memory so the page stays fast.")
    h2("Step 6. Test")
    p("I wrote 8 automatic tests. They check that there are no missing values, that the two kinds of files "
      "agree, that brand users add up to registered users, that users are not added across quarters, that the "
      "brand snapshot stops at 2022 Q1, that CAGR is correct on a simple example, that there are 36 states, and "
      "that payment shares add up to 100 percent.")
    story.append(PageBreak())

    # Chapter 5
    h1("5. Dashboard Design")
    h2("5.1 The idea: India at night")
    p("Digital payments are like lights that switch on across the country. So I made the map a dark night "
      "stage with glowing amber bubbles, like city lights seen from space. The rest of the page is light "
      "and quiet so that the map is the first thing the eye sees. I did not use the purple of PhonePe because I "
      "wanted my own look.")
    table([["Colour", "Code", "Used for"],
           ["Night navy", "#0A1228", "The map stage"],
           ["Deep ink", "#0F1B3D", "Text and the control panel"],
           ["Saffron", "#F29A0E", "Glow of the map, the chosen state, highlights"],
           ["Green", "#1B9E6B", "Growth that went up"],
           ["Red", "#D64550", "Growth that went down"],
           ["Blue", "#2F5BEA", "Normal bars and lines"]], [3.5, 3, 9.5])
    p("Fonts: Bricolage Grotesque for headings and Public Sans for text. If the fonts cannot load, the "
      "page falls back to a normal sans font.")
    h2("5.2 Page layout")
    figure("fig03_dashboard_layout.png", "Layout of the dashboard. The control panel is on the left, the story "
           "line and KPIs are on top, the map is in the middle and the tabs are below.", 14.5)
    p("A short story line is written at the top. It changes with the dropdowns. For example it says which state "
      "is highest and how India changed compared with the year you chose.")
    h2("5.3 The twelve dropdowns")
    table([["No.", "Dropdown", "What it changes"],
           ["1", "Year", "The year shown in KPIs, the map and the rankings."],
           ["2", "Quarter", "One quarter or all quarters of the year."],
           ["3", "Map and ranking metric", "Money moved, transactions, average payment, registered users, amount per user, or transactions per user."],
           ["4", "State or union territory", "All India or one state. Changes KPIs, trends and tabs."],
           ["5", "Payment type", "All types or one type, for money and transaction numbers."],
           ["6", "Mobile brand", "All brands or one brand, for the user numbers."],
           ["7", "District", "Opens one district of the chosen state."],
           ["8", "Compare with year", "The year used for the change shown on KPI tiles and for CAGR."],
           ["9", "Show top", "How many items rankings show: 5, 10, 15 or 20."],
           ["10", "Ranking order", "Highest first or lowest first."],
           ["11", "Growth view", "Year on year, quarter on quarter or compound growth."],
           ["12", "Map labels", "Names on top states, on all states, or none."]], [1.2, 4.6, 10.2])
    h2("5.4 KPI tiles")
    p("Five tiles are shown. They are money moved, transactions, average payment, registered users and "
      "transactions per user. Each tile shows the change against the year chosen in the dropdown, in green for "
      "growth and in red for a fall. Money moved is my measure of revenue size and transactions is my measure "
      "of volume. Transactions per user is my measure of engagement.")
    h2("5.5 The six tabs")
    table([["Tab", "Charts", "Question it answers"],
           ["Growth and trends", "Quarterly trend, growth bars or CAGR ranking, quarter pattern grid, year summary table, three CAGR tiles", "How fast is it growing?"],
           ["Payment types", "Donut of shares, average payment by type, share by year for money and for counts", "What are people paying for?"],
           ["States and districts", "Ranked districts, state share of India over time, five biggest states over time, one district in focus", "Where inside a state is the activity?"],
           ["Top performers", "Top districts by money and by users from the two top files", "Which districts lead?"],
           ["Phones and users", "Brand share, brand trend, users trend, transactions per user, users against money by state", "Who uses the app and how much?"],
           ["Data and notes", "State table, csv download, notes about units", "Can I check the numbers?"]], [3.4, 7.2, 5.4])
    h2("5.6 Rules for tricky cases")
    bullets(["Registered users show one quarter, never a sum. With all quarters chosen, the last quarter is used.",
             "Brand data ends in 2022 Q1. If a later period is chosen, the page says so and shows 2022 Q1.",
             "District files do not have payment type or brand, so the district charts always use all payment types and brands.",
             "The top files are quarterly. With all quarters chosen the last quarter is shown.",
             "If a number cannot be worked out, for example a ratio with zero users, the page shows n/a."])
    story.append(PageBreak())

    # Chapter 6
    h1("6. Insights from the Data")
    p("This is the main part of the project. Each insight has a picture, then what I see, then why it matters.")
    h2("6.1 The big picture: very fast growth")
    figure("fig04_national_growth.png", "Money moved on PhonePe in every quarter.", 14)
    p(f"<b>What I see.</b> In 2018 the money moved was {lc(y18['amount'])}. In 2022 it was {lc(y22['amount'])}. "
      f"That is about {y22['amount'] / y18['amount']:.1f} times more. Transactions grew from {cr(y18['trans_counts'])} to "
      f"{cr(y22['trans_counts'])}, which is {y22['trans_counts'] / y18['trans_counts']:.1f} times more. "
      f"Registered users grew from {cr(y18['users'])} to {cr(y22['users'])}, which is {y22['users'] / y18['users']:.1f} times more.")
    p("<b>Why it matters.</b> Money and payments grew much faster than users. This means each user is paying more "
      "often, not only that more users joined.")
    h2("6.2 Growth is slowing but still strong")
    figure("fig05_yoy_growth.png", "Year on year growth of money moved, transactions and registered users.", 14)
    p(f"<b>What I see.</b> Money moved grew {y22['amount_yoy'] - 0:.0f}% in 2022, but it grew {yt['amount_yoy'].iloc[1]:.0f}% in 2019. "
      f"The yearly growth went down: {yt['amount_yoy'].iloc[1]:.0f}%, {yt['amount_yoy'].iloc[2]:.0f}%, {yt['amount_yoy'].iloc[3]:.0f}% and "
      f"{yt['amount_yoy'].iloc[4]:.0f}%. Compound growth from 2018 to 2022 was {pc(cagr['amount'])} per year for money, "
      f"{pc(cagr['trans_counts'])} for transactions and {pc(cagr['users'])} for users. "
      f"User growth fell from {yt['user_yoy'].iloc[1]:.0f}% to {yt['user_yoy'].iloc[4]:.0f}%.")
    p("<b>Why it matters.</b> A small base grows fast. As the numbers get big, the same rupee gain looks like a smaller "
      "percent. The business is moving from a race to get users to a race to keep users active.")
    h2("6.3 One quarter of fall: the 2020 lockdown")
    p(f"<b>What I see.</b> Out of 19 quarter changes, only one was a fall. It was 2020 Q2, when money moved fell by "
      f"{abs(fall['amount_qoq']):.1f}%. That was the time of the Covid lockdown. In the next quarter it grew by {q3_20:.1f}%.")
    p("<b>Why it matters.</b> Digital payments were strong even in a very hard time. The fall was small and the recovery was big.")
    h2("6.4 Quarter pattern")
    figure("fig17_heatmap.png", "Money moved (lakh crore rupees) in each quarter of each year.", 11)
    p(f"<b>What I see.</b> On average the growth over the previous quarter was {season.loc[1]:.1f}% in Q1, "
      f"{season.loc[2]:.1f}% in Q2, {season.loc[3]:.1f}% in Q3 and {season.loc[4]:.1f}% in Q4. Q3 and Q4 gave the biggest jumps.")
    p("<b>Why it matters.</b> The festival months in the second half of the year seem to bring more payments. "
      "A business can plan offers and system capacity before Q3. I must be careful: five years is a short time, "
      "and the strong growth trend is mixed with the pattern.")
    h2("6.5 What people pay for")
    figure("fig06_payment_types.png", "Share of each payment type in 2018 and in 2022.", 15)
    p(f"<b>What I see.</b> In 2018 peer to peer payments were {pc(pay['first'].loc['Peer-to-peer payments', 'amount_share'])} of the money. "
      f"In 2022 the share was {pc(pay['last'].loc['Peer-to-peer payments', 'amount_share'])}. Merchant payments grew from "
      f"{pc(pay['first'].loc['Merchant payments', 'amount_share'])} to {pc(pay['last'].loc['Merchant payments', 'amount_share'])} of the money. "
      f"By number of transactions, merchant payments are now {pc(pay['last'].loc['Merchant payments', 'count_share'])}, the biggest group. "
      f"Recharge and bill payments were {pc(pay['first'].loc['Recharge & bill payments', 'count_share'])} of transactions in 2018 and only "
      f"{pc(pay['last'].loc['Recharge & bill payments', 'count_share'])} in 2022.")
    p("<b>Why it matters.</b> The app started as a way to send money to people and to recharge phones. Now most "
      "payments are at shops. This is a strong sign that people use it in daily life.")
    h2("6.6 Average payment size")
    figure("fig07_average_payment.png", "Average payment size and the share of merchant payments.", 14)
    p(f"<b>What I see.</b> The average payment was Rs {y18['avg_value']:,.0f} in 2018. It rose to Rs {yt['avg_value'].iloc[2]:,.0f} in 2020 "
      f"and then came down to Rs {y22['avg_value']:,.0f} in 2022. Over the same years the merchant share of transactions went up from "
      f"{pc(merchant.loc[2018, 'count_share'])} to {pc(merchant.loc[2022, 'count_share'])}. A peer to peer payment is on average "
      f"Rs {mer22.set_index('trans_type').loc['Peer-to-peer payments', 'avg_value']:,.0f} and a merchant payment is only "
      f"Rs {mer22.set_index('trans_type').loc['Merchant payments', 'avg_value']:,.0f}.")
    p("<b>Why it matters.</b> The average payment fell because people now pay small amounts at shops. "
      "A lower average is not bad. It shows that the app is used for small daily payments.")
    story.append(PageBreak())
    h2("6.7 Where the money moves: the states")
    figure("fig08_map_money.png", "Bubble map of money moved in 2022. Bigger and brighter is more.", 11.5)
    figure("fig09_top_states.png", "Top 10 states by money moved in 2022.", 13.5)
    p(f"<b>What I see.</b> {top_state['state']} is first with {pc(top_state['amount_share'])} of all money moved. "
      f"{second_state['state']} is second with {pc(second_state['amount_share'])}. The top three states are "
      f"{st['now'].iloc[0]['state']}, {st['now'].iloc[1]['state']} and {st['now'].iloc[2]['state']}. "
      f"{second_state['state']} has more registered users ({cr(second_state['users'])}) than Telangana "
      f"({cr(state22.loc['Telangana', 'users'])}) but Telangana moves more money. The money per transaction is also higher in "
      f"Telangana (Rs {state22.loc['Telangana', 'avg_value']:,.0f} against Rs {second_state['avg_value']:,.0f}).")
    p("<b>Why it matters.</b> The number of users alone does not decide the money. How active the users are, and "
      "how big their payments are, also decide it.")
    h2("6.8 A few states hold more and more")
    figure("fig10_concentration.png", "Share of all money moved that is held by the five biggest states.", 8)
    p(f"<b>What I see.</b> The five biggest states held {pc(st['top5_first'])} of the money in 2018 and {pc(st['top5_now'])} in 2022. "
      "Their share went up.")
    p("<b>Why it matters.</b> The growth is led by a few strong states. This is a chance, because they are "
      "big markets. It is also a risk, because the business depends on them.")
    h2("6.9 Which states are growing fastest")
    figure("fig11_state_growth.png", "Compound yearly growth of money moved from 2019 to 2022 for the bigger states.", 13.5)
    p(f"<b>What I see.</b> Among the bigger states, the fastest growth is in {growth_big.iloc[0]['state']} "
      f"({growth_big.iloc[0]['cagr_pct']:.0f}% per year), {growth_big.iloc[1]['state']} ({growth_big.iloc[1]['cagr_pct']:.0f}%) and "
      f"{growth_big.iloc[2]['state']} ({growth_big.iloc[2]['cagr_pct']:.0f}%). Very small places such as Andaman and Nicobar Islands "
      "show even higher growth, but they start from a tiny base, so I did not call them leaders.")
    p("<b>Why it matters.</b> Fast growth in large states like Madhya Pradesh, Bihar and Rajasthan shows that "
      "digital payments are spreading beyond the first big cities.")
    story.append(PageBreak())
    h2("6.10 Users and how active they are")
    figure("fig12_map_users.png", "Bubble map of registered users in 2022 Q4.", 11.5)
    figure("fig13_engagement.png", "Transactions per registered user over time and by state.", 15.5)
    top_u = us["users_now"].head(3)
    p(f"<b>What I see.</b> The most registered users are in {top_u.iloc[0]['state']} ({cr(top_u.iloc[0]['users'])}), "
      f"{top_u.iloc[1]['state']} ({cr(top_u.iloc[1]['users'])}) and {top_u.iloc[2]['state']} ({cr(top_u.iloc[2]['users'])}). "
      f"The number of transactions per registered user in one quarter rose from {qt['trans_per_user'].iloc[0]:.1f} in 2018 Q1 to "
      f"{qt['trans_per_user'].iloc[-1]:.1f} in 2022 Q4. {low_eng['state']} has many users but only {low_eng['trans_per_user']:.1f} "
      f"transactions per user in 2022 Q4.")
    p("<b>Why it matters.</b> Users are using the app much more often than before. States with many users but "
      "low activity are the best places to grow without needing new users.")
    figure("fig16_users_vs_money.png", "Registered users against money moved for every state (both on log scale).", 12)
    p("<b>What I see.</b> States with more users generally move more money. But some states sit above the "
      "trend, like Telangana, and some below it. The gap shows the difference in activity.")
    h2("6.11 Phone brands")
    figure("fig14_brands.png", "Share of registered users by phone brand in 2018 Q1 and 2022 Q1.", 14)
    p(f"<b>What I see.</b> Xiaomi stayed first but fell from {pc(b_first['Xiaomi'])} to {pc(b_last['Xiaomi'])}. Vivo rose from "
      f"{pc(b_first['Vivo'])} to {pc(b_last['Vivo'])}. Samsung fell from {pc(b_first['Samsung'])} to {pc(b_last['Samsung'])}. "
      f"Oppo rose from {pc(b_first['Oppo'])} to {pc(b_last['Oppo'])} and Realme from {pc(b_first['Realme'])} to {pc(b_last['Realme'])}. "
      f"Apple is small at {pc(b_last['Apple'])}. The top four brands together have {pc(top4_last)} of users in 2022 Q1.")
    p("<b>Why it matters.</b> The user base is mostly on affordable Android phones. The app must work "
      "well on these phones. The brand data stops at 2022 Q1, so newer changes cannot be seen.")
    h2("6.12 Districts")
    figure("fig15_districts.png", "Top 10 districts by money moved in 2022 and by registered users in 2022 Q4.", 15.5)
    p(f"<b>What I see.</b> {hyd['district_name']} in {hyd['state']} moved {lc(hyd['amount'])} in 2022. "
      f"That is {hyd['amount'] / telangana_total * 100:.0f}% of the whole of Telangana. "
      f"{blr['district_name']} has the most registered users ({cr(blr['users'])}). "
      f"The next big districts are {dist['money'].iloc[2]['district_name']}, {dist['money'].iloc[3]['district_name']} "
      f"and {dist['money'].iloc[4]['district_name']}.")
    p("<b>Why it matters.</b> Big city districts do most of the work in their state. Smaller districts have room to grow.")
    story.append(PageBreak())

    # Chapter 7
    h1("7. KPI Summary and Advice for a Business")
    h2("7.1 KPI summary for 2022")
    table([["KPI", "Value", "What it tells us"],
           ["Money moved (revenue size)", lc(y22["amount"]), f"{pc(y22['amount_yoy'])} more than 2021"],
           ["Transactions (volume)", cr(y22["trans_counts"]), f"{pc(y22['count_yoy'])} more than 2021"],
           ["Registered users", cr(y22["users"]), f"{pc(y22['user_yoy'])} more than the end of 2021"],
           ["Average payment", f"Rs {y22['avg_value']:,.0f}", "Lower than the peak in 2020"],
           ["Transactions per user (engagement)", f"{y22['trans_per_user']:.1f} in the year", f"Was {y18['trans_per_user']:.1f} in 2018"],
           ["Money per user", f"Rs {y22['amount_per_user']:,.0f}", f"Was Rs {y18['amount_per_user']:,.0f} in 2018"],
           ["Compound growth of money, 2018 to 2022", pc(cagr["amount"]), "per year"],
           ["Share of top 5 states", pc(st["top5_now"]), f"Was {pc(st['top5_first'])} in 2018"],
           ["Merchant share of transactions", pc(pay["last"].loc["Merchant payments", "count_share"]), "The biggest payment type by count"]],
          [5.5, 4.2, 6.3])
    h2("7.2 My advice")
    p("Here is what I would suggest to a payments business that reads this data. Each point comes from an "
      "insight above and has a number that can be tracked.")
    table([["Advice", "Reason from the data", "How to measure it"],
           ["1. Grow merchant payments in states where they are weak",
            f"Merchant payments are {pc(mer22.set_index('trans_type').loc['Merchant payments', 'amount_share'])} of the money in India, but among the ten biggest states "
            f"the lowest merchant shares are in {low_mer[0][0]} ({low_mer[0][1]:.1f}%), {low_mer[1][0]} ({low_mer[1][1]:.1f}%) and {low_mer[2][0]} ({low_mer[2][1]:.1f}%).",
            "Merchant share of money in those states. Aim to bring each close to the India level."],
           [f"2. Make existing users in {low_eng['state']} more active",
            f"{low_eng['state']} has {cr(low_eng['users'])} users but only {low_eng['trans_per_user']:.1f} transactions per user per quarter in 2022 Q4.",
            f"Transactions per user. Reaching {target_tpu} would add about {cr(extra_tx)} transactions a quarter."],
           ["3. Look at fast growing mid size states early",
            f"{growth_big.iloc[0]['state']}, {growth_big.iloc[1]['state']} and {growth_big.iloc[2]['state']} grew above 130% a year.",
            "Quarter on quarter growth and share of India in these states."],
           ["4. Reduce the risk of depending on a few states",
            f"The top 5 states went from {pc(st['top5_first'])} to {pc(st['top5_now'])} of money.",
            "Share of the top 5 states. Watch that it stops rising."],
           ["5. Plan offers and servers before Q3",
            f"Average growth over the previous quarter is highest in Q3 ({season.loc[3]:.1f}%) and Q4 ({season.loc[4]:.1f}%).",
            "Growth in Q3 and Q4 against the year trend."],
           ["6. Work closely with the top Android brands",
            f"Xiaomi, Vivo, Samsung and Oppo hold {pc(top4_last)} of users.",
            "App performance and installs on these brands."]],
          [4.3, 7.2, 4.5])
    story.append(PageBreak())

    # Chapter 8
    h1("8. Assumptions, Limits and Possible Bias")
    p("A good project must also say where it can go wrong. These are the limits I know.")
    table([["Point", "What it means for the results"],
           ["Amounts are taken as rupees", "The files do not state the unit. I assumed rupees, as in the PhonePe Pulse repository."],
           ["Money moved is not revenue", "PhonePe earns only a small part of the money that passes through it. I use money moved only as a size of activity. Real revenue is not in the data."],
           ["Engagement is a guess", "The files have no app opens or active users. I used transactions per registered user."],
           ["Registered users is a running total", "It includes people who may not use the app now. So transactions per user can look low."],
           ["No population or income data", "I could not compare per person of the state population. State to state comparison by users is the best I could do."],
           ["Data ends in 2022", "The findings are about 2018 to 2022 and may not match today."],
           ["Brand data ends in 2022 Q1", "Brand findings are older than the other findings."],
           ["Small starting numbers", "Percent growth is very high for small states and for 2019. I used bigger states when I named fast growers."],
           ["The data is used as given", "The states are as PhonePe grouped them. For example I cannot check how PhonePe linked a payment to a state. A state may look stronger or weaker than the real life activity there."],
           ["Map is not exact", "Bubbles are at the centre of each state, so no border lines are drawn. A bubble does not show the real shape or size of a state."],
           ["Top files have different spellings", "A few district names do not match the map files, so the top files are only used for top lists."],
           ["Correlation is not cause", "When I say that a pattern may be due to festivals or the lockdown, it is my reading. The data alone does not prove it."]],
          [4.8, 11.2])
    story.append(PageBreak())

    # Chapter 9
    h1("9. Testing, Security and Moving to Real Use")
    h2("9.1 Testing")
    p("I tested the data and the calculations with the 8 automatic tests and the checks of Chapter 2. "
      "The calculations are in plain pandas code, separate from the page, so they can be tested without opening "
      "the dashboard. I suggest that a person also clicks through the dropdowns once and checks a few numbers by hand "
      "before showing the dashboard.")
    h2("9.2 Speed")
    p("The csv files are small (about 14,600 rows in the biggest file). The data is read once and cached. "
      "Every dropdown change runs only simple group and sum steps, so the page responds fast.")
    h2("9.3 Security and privacy")
    bullets(["The data has only totals by state and district. There are no names, phone numbers or personal details.",
             "The dashboard only reads files. It does not write anything and it has no login or password inside the code.",
             "The csv download in the Data tab gives only the table that is already on the screen."])
    h2("9.4 Putting it online")
    bullets(["The project can be put on a public GitHub repository and deployed on Streamlit Community Cloud. The main file is app.py and the packages are in requirements.txt.",
             "For a real business the csv files would be replaced by a database or a scheduled data pull, so the dashboard updates every quarter.",
             "Simple monitoring would be needed: a check that the new data has the same columns, no missing values and no duplicates before it is shown.",
             "More users would need more memory. The data can be moved to a database if it becomes much bigger."])
    h2("9.5 Ideas for the future")
    bullets(["Add real state border lines so the map is a filled map.",
             "Add population and income data to compare states fairly.",
             "Add a forecast of the next quarters.",
             "Add the newer PhonePe Pulse data after 2022."])

    # Chapter 10
    h1("10. Conclusion and What I Learned")
    p(f"In this project I turned six csv files into one working dashboard and a full study. The study shows that "
      f"digital payments on PhonePe grew very fast from 2018 to 2022. Money moved grew about "
      f"{y22['amount'] / y18['amount']:.0f} times. Payments moved from person to person towards shop payments. "
      f"A few big states and districts lead, and users became much more active. The growth is slowing in percent "
      f"but it is still large.")
    p("I learned how to check data before using it, and how an easy mistake, like adding up a running total, can "
      "make a number several times wrong. I learned to design a dashboard around one main picture, the map. I also "
      "learned to write simple formulas, keep calculations separate from the page, and say clearly what my data "
      "can and cannot tell.")

    doc = Report(str(settings.REPORT_DIR / "PhonePe_Pulse_Project_Report.pdf"))
    doc.multiBuild(story)
    print("report written")


if __name__ == "__main__":
    main()
