"""Generate single-player counterfactuals in metres and rank them for replay."""

from math import dist, hypot, isclose

from .data import NAMES, features, metric
from .model import predict

STEPS_M = (0.5, 1.0, 2.0)
MIN_SEPARATION_M = 0.5
MIN_DELTA_PP = 1.0

METRIC_LABELS = {
    "outfield_in_cone": ("defensores no corredor", ""),
    "nearest_outfield_m": ("distância ao defensor mais próximo", " m"),
    "gk_depth_m": ("profundidade do goleiro", " m"),
    "gk_ray_offset_m": ("distância do goleiro à reta bola–centro do gol", " m"),
}


def _moves(frame, ball):
    opponents = [i for i, p in enumerate(frame) if p["teammate"] is False]
    keeper, = [i for i in opponents if frame[i]["position"]["name"] == "Goalkeeper"]
    defender = min(
        (i for i in opponents if i != keeper),
        key=lambda i: (dist(ball, metric(frame[i]["location"])), frame[i]["player"]["id"]),
    )
    bx, by = ball
    target_x = min(bx + 2, 105)
    target_y = by + (34 - by) * (target_x - bx) / (105 - bx)
    x, y = metric(frame[defender]["location"])
    dx, dy = target_x - x, target_y - y
    length = hypot(dx, dy)
    unit = (dx / length, dy / length) if length else (0, 0)
    directions = [
        (defender, "defender", "toward_lane", unit, length),
        (keeper, "goalkeeper", "negative_y", (0, -1), float("inf")),
        (keeper, "goalkeeper", "positive_y", (0, 1), float("inf")),
    ]
    for i, role, direction, (ux, uy), limit in directions:
        x, y = metric(frame[i]["location"])
        for step in STEPS_M:
            yield i, role, direction, step, (x + step * ux, y + step * uy), limit


def _reject(destination, step, limit, others):
    x, y = destination
    if step > limit + 1e-9:
        return "overshoots_target"
    if not (0 <= x <= 105 and 0 <= y <= 68):
        return "outside_pitch"
    if any(dist(destination, position) < MIN_SEPARATION_M for position in others):
        return "player_overlap"
    return None


def _number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _explain(move, changes, delta):
    clauses = []
    for name, values in changes.items():
        label, unit = METRIC_LABELS[name]
        clauses.append(f"{label} de {_number(values['before'])}{unit} para {_number(values['after'])}{unit}")
    metrics = ", ".join(clauses) or "métricas defensivas idênticas"
    return (
        f"{move['player']} a {_number(move['displacement_m'])} m da posição observada: "
        f"{metrics}. Variação estimada de xG de {_number(delta)} pp."
    )


def analyze(event, model):
    """Score a single eligible shot and keep all candidates for audit."""
    original = features(event)
    if original is None:
        raise ValueError(f"Freeze frame inelegível no chute {event['id']}")
    observed = predict(model, original)
    original_features = dict(zip(NAMES, original, strict=True))
    shot = event["shot"]
    frame = shot["freeze_frame"]
    ball = metric(event["location"])
    scenarios = []
    rejections = []

    for i, role, direction, step, destination, limit in _moves(frame, ball):
        actor = frame[i]
        x, y = destination
        move = {
            "player_id": actor["player"]["id"], "player": actor["player"]["name"],
            "role": role, "direction": direction, "displacement_m": step,
            "from_xy": actor["location"], "to_xy": [x * 120 / 105, y * 80 / 68],
        }
        others = [ball] + [metric(p["location"]) for j, p in enumerate(frame) if j != i]
        reason = _reject(destination, step, limit, others)
        if reason:
            rejections.append({**move, "reason": reason})
            continue

        alternative = frame.copy()
        alternative[i] = {**actor, "location": move["to_xy"]}
        modified_event = {**event, "shot": {**shot, "freeze_frame": alternative}}
        vector = features(modified_event)
        probability = predict(model, vector)
        delta = 100 * (probability - observed)
        values = dict(zip(NAMES, vector, strict=True))
        changes = {
            name: {"before": original_features[name], "after": values[name]}
            for name in METRIC_LABELS
            if not isclose(values[name], original_features[name], abs_tol=1e-10)
        }
        scenarios.append({
            **move, "features": values, "changed_metrics": changes,
            "contextual_xg": probability, "delta_pp": delta,
            "score": abs(delta) / (1 + step), "explanation": _explain(move, changes, delta),
        })

    eligible = (s for s in scenarios if abs(s["delta_pp"]) >= MIN_DELTA_PP)
    selected = max(eligible, default=None, key=lambda s: (
        s["score"], abs(s["delta_pp"]), -s["displacement_m"],
    ))
    return {
        "id": event["id"], "index": event["index"], "player": event["player"]["name"],
        "minute": event["minute"], "location": event["location"], "outcome": shot.get("outcome", {}).get("name"),
        "contextual_xg": observed, "statsbomb_xg": shot.get("statsbomb_xg"),
        "original_features": original_features, "scenarios": scenarios,
        "rejections": rejections, "selected": selected,
    }
