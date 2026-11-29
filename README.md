# PhonePe Pulse: Data Visualization and Exploration

An interactive dashboard and a full study of digital payments in India, built from the PhonePe Pulse data (2018 Q1 to 2022 Q4).
The dashboard has an India map with state borders, 6 KPI cards, 12 dropdowns and more than 30 charts.

**Live app:** https://REPLACE-WITH-YOUR-APP-NAME.streamlit.app
**Insights report:** [report/PhonePe_Pulse_Project_Report.pdf](report/PhonePe_Pulse_Project_Report.pdf)
**EDA notebook:** [notebooks/PhonePe_Pulse_EDA.ipynb](notebooks/PhonePe_Pulse_EDA.ipynb)

## Problem statement

The PhonePe Pulse repository holds a large amount of payment data. The goal is to process it and show it in a way that is easy to use,
so that anyone can find facts about digital payments in India.

## What the dashboard shows

| Part | Details |
|---|---|
| India map | States filled by the chosen metric, with state borders and a white outline on the selected state |
| KPI cards | Money moved, transactions, average payment, registered users, transactions per user, money per user, each with a trend line and change against a comparison year |
| 12 dropdowns | Year, quarter, comparison year, growth view, state, district, metric, payment type, mobile brand, top N, ranking order, map labels |
| Growth | Year on year, quarter on quarter and compound growth (CAGR) |
| 6 tabs | Overview, Growth and trends, Payment types, Geography and districts, Users and devices, Data and notes |

## Main findings

- Money moved grew about 40 times from 2018 to 2022, which is 150.8% compound growth per year.
- Growth is slowing in percent but is still very high. Only one quarter fell: 2020 Q2, the lockdown.
- Merchant payments rose from 10.4% to 52.7% of all transactions, and the average payment fell to Rs 1,635.
- 5 states carry half of the money moved. The top 10 districts carry 29.5%.
- Transactions per registered user in a quarter rose from 2.9 to 27.7.
- Registered users are a running total, so they must never be added across quarters.

## Data

Six csv files in `data/raw`: aggregated, map and top files for transactions and users. They cover 36 states and union territories,
732 state and district pairs and 20 quarters. All checks (missing values, duplicates, agreement between files) are in the notebook.

## Project structure

```
phonepe-plus-analysis/
├── .streamlit/
│   └── config.toml
├── data/
│   ├── geo/
│   ├── processed/
│   │   ├── district_quarter_master.csv
│   │   └── state_quarter_master.csv
│   └── raw/
│       ├── aggregated_transaction.csv
│       ├── aggregated_user.csv
│       ├── map_transaction.csv
│       ├── map_user.csv
│       ├── top_transaction.csv
│       └── top_user.csv
├── notebooks/
│   └── PhonePe_Pulse_EDA.ipynb
├── report/
│   └── PhonePe_Pulse_Project_Report.pdf
├── scripts/
│   ├── build_report_pdf.py
│   ├── make_report_images.py
│   ├── prepare_data.py
│   └── simplify_boundaries.py
├── src/
│   ├── __init__.py
│   ├── boundaries.py
│   ├── charts.py
│   ├── data_loader.py
│   ├── formatting.py
│   ├── geo.py
│   ├── insights.py
│   ├── metrics.py
│   ├── settings.py
│   └── theme.py
├── tests/
│   ├── __init__.py
│   └── test_metrics.py
├── .gitignore
├── app.py
├── requirements-dev.txt
└── requirements.txt
```

## How to run

1. Clone the repository and open the folder in a terminal.
2. Create and activate a virtual environment: `python -m venv venv`
3. Install the packages: `pip install -r requirements.txt`
4. Start the dashboard: `streamlit run app.py`

To run the notebook, the report scripts and the tests, install `pip install -r requirements-dev.txt` and then use:

- `jupyter notebook notebooks/PhonePe_Pulse_EDA.ipynb`
- `python scripts/prepare_data.py` to check and merge the files
- `python scripts/make_report_images.py` and `python scripts/build_report_pdf.py` to rebuild the report
- `pytest` to run the tests

## State borders

The map reads borders from `data/geo/india_states.geojson`. If the file is missing, the app tries to download one from public sources
and shrink it. You can also run `python scripts/simplify_boundaries.py your_file.geojson` to prepare your own file.
Use a file that follows the official map of India. Without borders the map falls back to bubbles at each state centre.

## Deploy on Streamlit Community Cloud

1. Push this folder to a public GitHub repository with `app.py` at the top level.
2. Open share.streamlit.io, sign in with GitHub and click Create app.
3. Choose the repository and branch, set the main file to `app.py` and deploy.

The whole project is about 7 MB, and the biggest file is under 2 MB, so it stays well inside GitHub limits.

## Assumptions and limits

- Amounts are taken as rupees. Money moved shows the size of activity and is not the revenue of PhonePe.
- Engagement is measured as transactions per registered user because the data has no app opens.
- Brand data ends in 2022 Q1. All findings describe 2018 to 2022.

## Author

Akshita Chauhan, B.E. Information Technology, Shree Swaminarayan Institute of Technology, Gandhinagar (GTU).
GitHub: [AkshitaChauhan3206](https://github.com/AkshitaChauhan3206) | LinkedIn: akshita-chauhan-it
