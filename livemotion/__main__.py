"""Run the replay analysis for a StatsBomb Open Data match."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .data import FINAL, REVISION, events, features, hashes, open_play
from .director import MIN_DELTA_PP, MIN_SEPARATION_M, STEPS_M, analyze
from .model import load_model


def fingerprint(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def report(match_id):
    records = events(match_id)
    model = load_model()
    shots = []
    excluded = []
    for event in records:
        if event["type"]["name"] != "Shot":
            continue
        if not open_play(event):
            excluded.append({"id": event["id"], "reason": "fora do recorte de bola rolando"})
            continue
        if features(event) is None:
            excluded.append({"id": event["id"], "reason": "atributos posicionais insuficientes"})
            continue
        shot = analyze(event, model)
        shot["freeze_frame"] = event["shot"]["freeze_frame"]
        shots.append(shot)
    ranked = sorted((s for s in shots if s["selected"]),
                    key=lambda s: (-s["selected"]["score"], s["index"]))
    return {
        "match_id": match_id,
        "source": "StatsBomb Open Data",
        "teams": [event["team"]["name"] for event in records
                  if event["type"]["name"] == "Starting XI"],
        "revision": REVISION,
        "raw_events_sha256": hashes()[str(match_id)],
        "events_canonical_sha256": fingerprint(records),
        "model_canonical_sha256": fingerprint(model),
        "selection": {"steps_m": STEPS_M, "min_separation_m": MIN_SEPARATION_M,
                      "min_abs_delta_pp": MIN_DELTA_PP, "score": "abs(delta_pp)/(1+displacement_m)"},
        "highlight_ids": [s["id"] for s in ranked[:2]],
        "excluded_shots": excluded,
        "shots": shots,
    }


def write_outputs(result, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        staging = Path(temp)
        (staging / "replays.json").write_text(
            json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
            encoding="utf-8",
        )
        columns = ["id", "minute", "player", "outcome", "contextual_xg", "statsbomb_xg",
                   "moved_player", "displacement_m", "scenario_xg", "delta_pp",
                   "score", "highlight", "explanation"]
        with (staging / "shots.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            for shot in result["shots"]:
                scenario = shot["selected"] or {}
                row = {key: shot[key] for key in columns[:6]}
                row.update(moved_player=scenario.get("player"), scenario_xg=scenario.get("contextual_xg"),
                           highlight=shot["id"] in result["highlight_ids"])
                for key in ("displacement_m", "delta_pp", "score", "explanation"):
                    row[key] = scenario.get(key)
                writer.writerow(row)
        for filename in ("shots.csv", "replays.json"):
            os.replace(staging / filename, output / filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--match-id", type=int, default=FINAL)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    result = report(args.match_id)
    write_outputs(result, args.out)
    print(f"{len(result['shots'])} finalizações, {len(result['highlight_ids'])} destaques em {args.out}")


if __name__ == "__main__":
    main()
