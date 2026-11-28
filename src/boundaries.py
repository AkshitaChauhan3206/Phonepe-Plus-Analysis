"""Border lines of India and its states: find a geojson file, shrink it and match its states to our data."""

import difflib
import json
import re
import urllib.request

import numpy as np

from . import settings
from .geo import STATE_CENTRES

# The geojson file with the state borders lives here
GEO_FILE = settings.ROOT / "data" / "geo" / "india_states.geojson"

# Public places where a state geojson can be downloaded. Each one is checked before it is used.
SOURCES = [
    "https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/"
    "e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson",
    "https://raw.githubusercontent.com/geohacker/india/master/state/india_state.geojson",
    "https://raw.githubusercontent.com/datameet/maps/master/website/docs/data/geojson/states.geojson",
    "https://raw.githubusercontent.com/Subhash9325/GeoJson-Data-of-Indian-States/master/Indian_States",
]

# Old or short names that a boundary file may use
ALIASES = {
    "nct of delhi": "delhi", "national capital territory of delhi": "delhi",
    "orissa": "odisha", "uttaranchal": "uttarakhand", "pondicherry": "puducherry",
    "andaman and nicobar": "andaman-&-nicobar-islands",
}


def clean_name(text):
    """Lower case name without signs, so that 'Jammu & Kashmir' and 'jammu-&-kashmir' look the same."""
    text = str(text).lower().replace("&", " and ").replace("-", " ")
    text = re.sub(r"[^a-z ]", "", text)
    return re.sub(r"\s+", " ", text).strip()


STATE_NAMES = {clean_name(key): key for key in STATE_CENTRES}


def match_state(name):
    """Find the state key of a name, or None when no good match exists."""
    cleaned = clean_name(name)
    if cleaned in ALIASES:
        cleaned = clean_name(ALIASES[cleaned])
    if cleaned in STATE_NAMES:
        return STATE_NAMES[cleaned]
    if cleaned.startswith("dadra") or cleaned.startswith("dadara") or cleaned.startswith("daman"):
        return "dadra-&-nagar-haveli-&-daman-&-diu"
    best = difflib.get_close_matches(cleaned, list(STATE_NAMES), n=1, cutoff=0.8)
    return STATE_NAMES[best[0]] if best else None


def _rings_of(geometry):
    """All lines of one polygon or multipolygon."""
    if not geometry:
        return []
    if geometry["type"] == "Polygon":
        polygons = [geometry["coordinates"]]
    elif geometry["type"] == "MultiPolygon":
        polygons = geometry["coordinates"]
    else:
        return []
    return [ring for polygon in polygons for ring in polygon]


def _read(path=GEO_FILE):
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["features"] if data.get("type") == "FeatureCollection" else [data]


def load_rings(path=GEO_FILE):
    """List of border lines, or None if the file is not there."""
    features = _read(path)
    if not features:
        return None
    rings = []
    for feature in features:
        rings.extend(_rings_of(feature.get("geometry")))
    return rings or None


def to_line_arrays(rings):
    """Join all lines into two lists. None marks the gap between two lines."""
    lon, lat = [], []
    for ring in rings:
        for point in ring:
            lon.append(point[0])
            lat.append(point[1])
        lon.append(None)
        lat.append(None)
    return {"lon": lon, "lat": lat}


def pick_name_field(features):
    """Find which property of the features holds the state name."""
    best_field, best_score = None, 0
    for field in (features[0].get("properties") or {}):
        score = sum(1 for f in features
                    if isinstance((f.get("properties") or {}).get(field), str)
                    and match_state(f["properties"][field]))
        if score > best_score:
            best_field, best_score = field, score
    return best_field, best_score


def load_states(path=GEO_FILE):
    """Geojson where every feature has its own id, plus the state key of every id.
    Features whose state is not found keep an id but have no state key."""
    features = _read(path)
    if not features:
        return None
    field, score = pick_name_field(features)
    ids, keys, kept = [], [], []
    for number, feature in enumerate(features):
        if not feature.get("geometry"):
            continue
        key = None
        if field and score >= 20:
            key = match_state((feature.get("properties") or {}).get(field, ""))
        feature_id = f"f{number}"
        kept.append({"type": "Feature", "id": feature_id, "properties": {},
                     "geometry": feature["geometry"]})
        ids.append(feature_id)
        keys.append(key)
    return {"geojson": {"type": "FeatureCollection", "features": kept},
            "ids": ids, "keys": keys, "matched": sum(k is not None for k in keys)}


def simplify_ring(points, tolerance):
    """Keep only the points that matter (Douglas Peucker method)."""
    pts = np.asarray(points, dtype=float)[:, :2]
    n = len(pts)
    if n <= 4:
        return pts
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        start, end = stack.pop()
        if end <= start + 1:
            continue
        a, b = pts[start], pts[end]
        middle = pts[start + 1:end]
        segment = b - a
        length = np.hypot(*segment)

        # Distance of every middle point from the straight line a to b
        if length == 0:
            dist = np.hypot(*(middle - a).T)
        else:
            dist = np.abs(segment[0] * (middle[:, 1] - a[1])
                          - segment[1] * (middle[:, 0] - a[0])) / length
        far = int(dist.argmax())
        if dist[far] > tolerance:
            index = start + 1 + far
            keep[index] = True
            stack.append((start, index))
            stack.append((index, end))
    out = pts[keep]
    return out if len(out) >= 4 else pts[[0, n // 3, 2 * n // 3, -1]]


def simplify_geometry(geometry, tolerance):
    """Simplify every line of a polygon or multipolygon."""
    def fix(ring):
        return np.round(simplify_ring(ring, tolerance), 3).tolist()

    if geometry["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": [fix(r) for r in geometry["coordinates"]]}
    if geometry["type"] == "MultiPolygon":
        return {"type": "MultiPolygon",
                "coordinates": [[fix(r) for r in poly] for poly in geometry["coordinates"]]}
    return None


def save_simplified(data, tolerance=0.01, target=GEO_FILE):
    """Shrink a geojson (already read as a dictionary) and save it. Names are kept."""
    features = data["features"] if data.get("type") == "FeatureCollection" else [data]
    out = []
    for feature in features:
        geometry = simplify_geometry(feature["geometry"], tolerance) if feature.get("geometry") else None
        if geometry:
            out.append({"type": "Feature", "properties": feature.get("properties") or {},
                        "geometry": geometry})
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"type": "FeatureCollection", "features": out},
                                 separators=(",", ":")), encoding="utf-8")
    return target


def download(timeout=6):
    """Try each public source. The first file that looks like Indian states is shrunk and saved."""
    for url in SOURCES:
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            features = data["features"] if data.get("type") == "FeatureCollection" else []
            if len(features) < 25:
                continue
            _, score = pick_name_field(features)
            if score >= 20:
                return save_simplified(data)
        except Exception:
            continue
    return None


def ensure_file():
    """Use the saved file, or try to download one. Returns True when a file is available."""
    return GEO_FILE.exists() or download() is not None
