"""Step 1 of the project: merge the six files, run checks and save the merged tables."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src import settings
from src.data_loader import load_tables
from src.metrics import build_district_master, build_state_master


def run_checks(tables):
    """Print simple quality checks: missing values, duplicates and file agreement."""
    for name, df in tables.items():
        print(f"{name}: {df.shape[0]} rows, {int(df.isna().sum().sum())} missing, "
              f"{int(df.duplicated().sum())} duplicates")

    # The aggregated file and the map file must give the same national amount
    agg = tables["aggregated_transaction"]["amount"].sum()
    mapped = tables["map_transaction"]["amount"].sum()
    print(f"Amount difference between aggregated and map files: {abs(agg - mapped) / agg:.2e}")

    # Brand users must add up to the registered users of the same quarter
    brand = tables["aggregated_user"].groupby(["year", "quarter"])["user_counts"].sum()
    reg = tables["map_user"].groupby(["year", "quarter"])["registered_user_counts"].sum()
    ratio = (brand / reg.loc[brand.index]).round(4)
    print(f"Brand users divided by registered users: min {ratio.min()}, max {ratio.max()}")


def main():
    tables = load_tables()
    run_checks(tables)

    settings.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    state_master = build_state_master(tables)
    district_master = build_district_master(tables)
    state_master.to_csv(settings.PROCESSED_DIR / "state_quarter_master.csv", index=False)
    district_master.to_csv(settings.PROCESSED_DIR / "district_quarter_master.csv", index=False)
    print(f"Saved {len(state_master)} state rows and {len(district_master)} district rows")


if __name__ == "__main__":
    main()
