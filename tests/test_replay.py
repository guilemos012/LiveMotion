"""Offline regression tests against a shot from StatsBomb Open Data.

Source: data/events/3869685.json at hudl/open-data@4b73468fc5b0f1950f9f66fada70ad3a4f9327cb.
Only the fields used in the checks are reproduced here.
"""

import math
import unittest
from copy import deepcopy

from livemotion.data import NAMES, features, metric
from livemotion.director import analyze
from livemotion.model import load_model, predict


def di_maria():
    players = [
        (29560, "Julián Álvarez", "Center Forward", True, 91.0, 50.1),
        (4445, "Jules Koundé", "Right Back", False, 111.7, 51.7),
        (8519, "Dayotchanculle Upamecano", "Left Center Back", False, 107.5, 48.1),
        (10481, "Aurélien Djani Tchouaméni", "Right Defensive Midfield", False, 110.4, 37.7),
        (5485, "Raphaël Varane", "Right Center Back", False, 101.6, 48.0),
        (6704, "Theo Bernard François Hernández", "Left Back", False, 93.8, 59.2),
        (3099, "Hugo Lloris", "Goalkeeper", False, 114.6, 35.1),
        (27886, "Alexis Mac Allister", "Left Center Midfield", True, 109.2, 53.3),
    ]
    return {
        "id": "ef86f4d9-7acd-4ed0-a5ec-9129079e8fbe", "index": 1178,
        "period": 1, "minute": 35, "second": 22, "timestamp": "00:35:22.647",
        "team": {"id": 779, "name": "Argentina"}, "type": {"name": "Shot"},
        "player": {"id": 2995, "name": "Ángel Fabián Di María Hernández"},
        "location": [111.8, 32.1],
        "shot": {
            "body_part": {"name": "Left Foot"}, "type": {"name": "Open Play"},
            "outcome": {"name": "Goal"}, "end_location": [120.0, 41.7, 0.5],
            "statsbomb_xg": 0.30340916,
            "freeze_frame": [
                {"player": {"id": pid, "name": name}, "position": {"name": role},
                 "teammate": teammate, "location": [x, y]}
                for pid, name, role, teammate, x, y in players
            ],
        },
    }


def move(event, player_id, destination):
    scenario = deepcopy(event)
    player, = (p for p in scenario["shot"]["freeze_frame"] if p["player"]["id"] == player_id)
    player["location"] = list(destination)
    return scenario


class ContextualReplayTests(unittest.TestCase):
    def setUp(self):
        self.event = di_maria()
        self.model = load_model()

    def test_experimental_original_and_two_independent_changes(self):
        # The historical defender fixture is deliberately outside the automatic 2 m limit.
        for pid, xy, expected, expected_cone in [
            (10481, (110.4, 37.7), 0.365426208, 0),
            (10481, (113.8, 34.3), 0.154450365, 1),
            (3099, (114.6, 35.1 + 1 / 0.85), 0.361887044, 0),
        ]:
            with self.subTest(pid=pid, xy=xy):
                vector = features(move(self.event, pid, xy))
                self.assertEqual(dict(zip(NAMES, vector))["outfield_in_cone"], expected_cone)
                self.assertAlmostEqual(predict(self.model, vector), expected, delta=0.0001)

    def test_identity_and_post_shot_invariance(self):
        original = features(self.event)
        self.assertEqual(original, features(move(self.event, 3099, (114.6, 35.1))))
        for key in ("outcome", "end_location", "statsbomb_xg"):
            del self.event["shot"][key]
        self.event["shot"]["deflected"] = True
        self.assertEqual(original, features(self.event))

    def test_missing_keeper_rejected(self):
        self.event["shot"]["freeze_frame"] = [
            p for p in self.event["shot"]["freeze_frame"] if p["player"]["id"] != 3099
        ]
        self.assertIsNone(features(self.event))

    def test_director_recomputes_and_selects_valid_single_player_changes(self):
        saved = deepcopy(self.event)
        result = analyze(self.event, self.model)
        self.assertEqual(saved, self.event)
        self.assertEqual(result, analyze(self.event, self.model))
        original = dict(zip(NAMES, features(saved)))
        self.assertEqual(result["statsbomb_xg"], 0.30340916)
        observed_xg = predict(self.model, features(saved))
        self.assertAlmostEqual(result["contextual_xg"], observed_xg)
        self.assertEqual(result["original_features"], original)
        self.assertTrue(result["scenarios"])
        for s in result["scenarios"]:
            with self.subTest(player=s["player_id"], xy=s["to_xy"]):
                copied = move(saved, s["player_id"], s["to_xy"])
                x, y = metric(s["to_xy"])
                self.assertTrue(0 <= x <= 105 and 0 <= y <= 68)
                self.assertIn(s["displacement_m"], (0.5, 1, 2))
                self.assertAlmostEqual(math.dist(metric(s["from_xy"]), (x, y)), s["displacement_m"])
                other_positions = [saved["location"]] + [
                    p["location"] for p in saved["shot"]["freeze_frame"] if p["player"]["id"] != s["player_id"]
                ]
                self.assertTrue(all(math.dist((x, y), metric(xy)) >= 0.5 - 1e-9 for xy in other_positions))
                v = features(copied)
                self.assertEqual(s["features"], dict(zip(NAMES, v)))
                prob = predict(self.model, v)
                self.assertAlmostEqual(s["contextual_xg"], prob)
                self.assertAlmostEqual(s["delta_pp"], 100 * (prob - observed_xg))
                self.assertAlmostEqual(s["score"], abs(s["delta_pp"]) / (1 + s["displacement_m"]))
                self.assertEqual(set(s["changed_metrics"]), {
                    key for key in NAMES if not math.isclose(original[key], s["features"][key], abs_tol=1e-9)
                })
        eligible = [s for s in result["scenarios"] if abs(s["delta_pp"]) >= 1]
        self.assertTrue(eligible)
        self.assertIn(result["selected"], eligible)
        self.assertEqual(result["selected"]["score"], max(s["score"] for s in eligible))

    def test_insignificant_changes_do_not_make_a_highlight(self):
        flat = dict(self.model, coefficients=[0.0] * len(NAMES))
        report = analyze(self.event, flat)
        self.assertTrue(report["scenarios"])
        self.assertIsNone(report["selected"])

    def test_collisions_with_visible_teammate_are_excluded(self):
        event = self.event
        frame = event["shot"]["freeze_frame"]
        teammate = next(p for p in frame if p["teammate"])
        teammate["location"] = [114.6, 35.1 + 1 / 0.85]
        report = analyze(event, self.model)
        self.assertTrue(report["rejections"])
        self.assertFalse(any(
            s["player_id"] == 3099 and s["direction"] == "positive_y" and s["displacement_m"] == 1
            for s in report["scenarios"]
        ))
