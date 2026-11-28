"""Makes a boundary geojson file small and saves it as data/geo/india_states.geojson.
Use: python scripts/simplify_boundaries.py input.geojson [tolerance]
With no input file the script tries to download one."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src import boundaries


def main():
    if len(sys.argv) > 1:
        source = Path(sys.argv[1])
        tolerance = float(sys.argv[2]) if len(sys.argv) > 2 else 0.01
        data = json.loads(source.read_text(encoding="utf-8"))
        target = boundaries.save_simplified(data, tolerance)
        print(f"Before: {source.stat().st_size / 1e6:.2f} MB, after: {target.stat().st_size / 1e6:.2f} MB")
    else:
        target = boundaries.download()
        print("Saved " + str(target) if target else "Download failed. Pass a geojson file as input.")

    states = boundaries.load_states()
    if states:
        print(f"Features: {len(states['ids'])}, matched to our 36 states: {states['matched']}")


if __name__ == "__main__":
    main()
