"""StatsBomb Open Data ingestion and pre-shot features."""
import hashlib
import json
from math import atan2, degrees, hypot
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
REVISION = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
FINAL = 3869685
NAMES = (
    "distance_m", "angle_deg", "header", "outfield_in_cone",
    "nearest_outfield_m", "gk_depth_m", "gk_ray_offset_m",
)


def hashes():
    manifest = json.loads((ROOT / "models/sources.json").read_text())
    if manifest["revision"] != REVISION:
        raise ValueError("Revisão dos dados incompatível com o manifesto.")
    return manifest["sha256"]


def events(match_id, cache=Path("data/cache")):
    """Read only verified data. An incomplete download never replaces a cache entry."""
    expected = hashes().get(str(match_id))
    if expected is None:
        raise ValueError(f"Partida {match_id} ausente do manifesto StatsBomb.")
    path = Path(cache) / f"{match_id}.json"
    cached = path.exists()
    if cached:
        raw = path.read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/hudl/open-data/{REVISION}/data/events/{match_id}.json"
        with urlopen(url, timeout=40) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"SHA-256 inválido para a partida {match_id} ({path}).")
    result = json.loads(raw)
    if not cached:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            handle.write(raw)
        Path(handle.name).replace(path)
    return result


def open_play(event):
    return (event["type"]["name"] == "Shot" and event["period"] <= 4
            and event["shot"]["type"]["name"] == "Open Play")


def metric(location):
    x, y = location[:2]
    return x * 105 / 120, y * 68 / 80


def features(event):
    """Seven features computed exclusively from shot origin, body part and freeze frame."""
    shot = event["shot"]
    x, y = metric(event["location"])
    dx, dy = 105 - x, 34 - y
    if dx <= 0:
        return None
    distance = hypot(dx, dy)
    angle = degrees(atan2(7.32 * dx, distance**2 - 3.66**2))

    keepers, outfield = [], []
    for player in shot.get("freeze_frame", []):
        if not player["teammate"]:
            group = keepers if player["position"]["name"] == "Goalkeeper" else outfield
            group.append(metric(player["location"]))
    if len(keepers) != 1 or not outfield:
        return None

    blockers = 0
    for ox, oy in outfield:
        fraction = (ox - x) / dx
        if 0 < fraction < 1 and y + fraction*(dy - 3.66) <= oy <= y + fraction*(dy + 3.66):
            blockers += 1
    gx, gy = keepers[0]
    return (
        distance, angle, int(shot["body_part"]["name"] == "Head"), blockers,
        min(hypot(ox - x, oy - y) for ox, oy in outfield), 105 - gx,
        abs(dx*(gy - y) - dy*(gx - x)) / distance,
    )
