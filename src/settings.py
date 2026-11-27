"""Project wide settings: folders, file names and the metric list used by the dashboard."""

from pathlib import Path

# Main folders of the project
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "report"
IMAGE_DIR = REPORT_DIR / "images"

# The six csv files given with the project
TABLE_NAMES = [
    "aggregated_transaction",
    "aggregated_user",
    "map_transaction",
    "map_user",
    "top_transaction",
    "top_user",
]
FILES = {name: RAW_DIR / f"{name}.csv" for name in TABLE_NAMES}

# Brand wise user data stops after the first quarter of 2022
LAST_BRAND_PERIOD = (2022, 1)

# Every metric the user can pick. divisor is used to make big numbers easy to read.
METRICS = {
    "Transaction amount": {
        "key": "amount", "divisor": 1e7, "unit": "Rs crore", "kind": "money",
        "words": "money moved",
    },
    "Transaction count": {
        "key": "trans_counts", "divisor": 1e5, "unit": "lakh transactions", "kind": "count",
        "words": "transactions",
    },
    "Average transaction value": {
        "key": "avg_value", "divisor": 1, "unit": "Rs per transaction", "kind": "rupee",
        "words": "average payment size",
    },
    "Registered users": {
        "key": "users", "divisor": 1e5, "unit": "lakh users", "kind": "count",
        "words": "registered users",
    },
    "Amount per registered user": {
        "key": "amount_per_user", "divisor": 1, "unit": "Rs per user", "kind": "rupee",
        "words": "money moved per user",
    },
    "Transactions per registered user": {
        "key": "trans_per_user", "divisor": 1, "unit": "transactions per user", "kind": "ratio",
        "words": "transactions per user",
    },
}

QUARTER_CHOICES = ["All quarters", "Q1", "Q2", "Q3", "Q4"]
GROWTH_CHOICES = ["Year on year", "Quarter on quarter", "Compound growth (CAGR)"]
ORDER_CHOICES = ["Highest first", "Lowest first"]
LABEL_CHOICES = ["Top states only", "All states", "No labels"]
TOP_N_CHOICES = [5, 10, 15, 20]
