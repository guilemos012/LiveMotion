"""Render static LiveMotion slides from the replay report."""
import argparse
import json
from pathlib import Path
from textwrap import fill

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Polygon
from mplsoccer import Pitch

from .data import metric

BG, FIELD, LINE = "#0a1017", "#101f29", "#536876"
WHITE, MUTED, LIME = "#f3f7fb", "#b4c5d1", "#cefb47"
ATTACK, DEFENCE, KEEPER = "#65d9f0", "#ff8d85", "#ffc267"
OUTCOMES = {
    "Goal": "Gol", "Blocked": "Bloqueada", "Saved": "Defendida",
    "Off T": "Para fora", "Wayward": "Sem direção", "Post": "Na trave",
    "Saved Off Target": "Defendida fora da direção do gol",
    "Saved To Post": "Defendida para a trave",
}
PRIORITY = {
    "ef86f4d9-7acd-4ed0-a5ec-9129079e8fbe": "di-maria",
    "54b889ec-6026-49ea-a913-e883dbe6e301": "messi",
    "d3ba40fa-09d6-4488-b17d-672aaa2928d7": "lautaro",
}
METRICS = {
    "outfield_in_cone": ("Defensores no corredor", "", 0),
    "nearest_outfield_m": ("Distância ao defensor mais próximo", " m", 2),
    "gk_depth_m": ("Profundidade do goleiro", " m", 2),
    "gk_ray_offset_m": ("Desvio do goleiro em relação ao eixo", " m", 2),
}

plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "path", "svg.hashsalt": "livemotion"})


def num(value, digits=2, signed=False):
    return format(value, f"{'+' if signed else ''}.{digits}f").replace(".", ",").replace("-", "−")


def xg(value):
    return f"{num(100 * value, 1)}%"


def text(fig, x, y, value, size=13, color=WHITE, bold=False, **kwargs):
    return fig.text(x, y, value, fontsize=size, color=color,
                    weight="bold" if bold else "normal", va="center", **kwargs)


def slide(section, title, subtitle):
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    text(fig, .055, .937, f"LIVEMOTION    /    {section.upper()}", 15, LIME, True)
    text(fig, .055, .862, title, 34, bold=True)
    text(fig, .055, .804, subtitle, 13, MUTED)
    fig.add_artist(Line2D([.055, .945], [.762, .762], transform=fig.transFigure, color=LINE, lw=.7))
    text(fig, .055, .039, "Fonte dos dados  ·  StatsBomb Open Data", 10, MUTED)
    return fig


def pitch(fig, box, limits):
    ax = fig.add_axes(box)
    Pitch(pitch_type="custom", pitch_length=105, pitch_width=68, pitch_color=FIELD,
          line_color=LINE, linewidth=1, goal_type="box").draw(ax=ax)
    ax.set_facecolor(FIELD)
    ax.set_xlim(*limits[0])
    ax.set_ylim(limits[1][1], limits[1][0])  # StatsBomb y increases toward the bottom.
    ax.set_aspect("equal", adjustable="box")
    return ax


def shot_limits(shot, move=None):
    points = [metric(p["location"]) for p in shot["freeze_frame"]]
    points.append(metric(shot["location"]))
    if move:
        points.append(metric(move["to_xy"]))
    xs, ys = zip(*points)
    return (min(72, min(xs) - 3), 109), (min(17, min(ys) - 3), max(51, max(ys) + 3))


def movement(ax, move, enlarged=False):
    start, end = metric(move["from_xy"]), metric(move["to_xy"])
    halo = 125 if enlarged else 98
    ax.scatter(*start, facecolor="none", edgecolor=WHITE, linewidth=1.2,
               s=halo, zorder=8)
    ax.scatter(*end, facecolor=LIME, edgecolor=BG, linewidth=1, s=halo * .52, zorder=9)
    ax.add_patch(FancyArrowPatch(start, end, color=LIME, arrowstyle="-|>", lw=1.6,
                                mutation_scale=13 if enlarged else 8, shrinkA=0, shrinkB=0,
                                zorder=10))


def freeze_frame(ax, shot, move=None):
    origin = metric(shot["location"])
    ax.add_patch(Polygon([origin, (105, 34 - 3.66), (105, 34 + 3.66)], closed=True,
                         facecolor=LIME, alpha=.18, edgecolor="none", zorder=2))
    for player in shot["freeze_frame"]:
        if move and player["player"]["id"] == move["player_id"]:
            continue
        keeper = not player["teammate"] and player["position"]["name"] == "Goalkeeper"
        color = KEEPER if keeper else ATTACK if player["teammate"] else DEFENCE
        ax.scatter(*metric(player["location"]), color=color, marker="s" if keeper else "o",
                   edgecolor=BG, linewidth=.9, s=92, zorder=5)
    ax.scatter(*origin, color=LIME, marker="*", edgecolor=BG, linewidth=.8, s=225, zorder=12)
    if move:
        movement(ax, move)


def legend(fig, y):
    x = .055
    for label, marker, color, width in [
        ("Finalizador", "*", LIME, .115), ("Companheiros", "o", ATTACK, .137),
        ("Defensores", "o", DEFENCE, .122), ("Goleiro", "s", KEEPER, .095),
        ("Corredor de finalização", "s", "#526844", .2),
    ]:
        text(fig, x, y, {"*": "★", "o": "●", "s": "■"}[marker], 14, color)
        text(fig, x + .019, y, label, 11, MUTED)
        x += width


def outcome(shot):
    return OUTCOMES.get(shot["outcome"], "Outro desfecho")


def shot_analysis(shot, matchup):
    fig = slide("Análise da finalização", shot["player"],
                f"{matchup}    /    {shot['minute']}′    /    {outcome(shot)}")
    freeze_frame(pitch(fig, [.055, .145, .60, .58], shot_limits(shot)), shot)
    legend(fig, .098)
    values = shot["original_features"]
    entries = [
        ("XG CONTEXTUAL", xg(shot["contextual_xg"])),
        ("DISTÂNCIA ATÉ O GOL", f"{num(values['distance_m'], 1)} m"),
        ("ÂNGULO ENTRE AS TRAVES", f"{num(values['angle_deg'], 1)}°"),
        ("DEFENSORES NO CORREDOR", str(values["outfield_in_cone"])),
    ]
    for i, (label, value) in enumerate(entries):
        y = .700 - i * .133
        text(fig, .716, y, label, 12, MUTED, True)
        text(fig, .716, y - .049, value, 29, LIME if i == 0 else WHITE, True)
    if shot["statsbomb_xg"] is not None:
        text(fig, .716, .143, f"xG StatsBomb  {xg(shot['statsbomb_xg'])}", 16, WHITE, True)
        text(fig, .716, .106, "Referência externa do lance observado", 11, MUTED)
    return fig


def what_if(shot, matchup):
    move = shot["selected"]
    fig = slide("E se?", shot["player"],
                f"{matchup}    /    {shot['minute']}′    /    Desfecho observado · {outcome(shot)}")
    limits = shot_limits(shot, move)
    for index, (x, label, probability) in enumerate([
        (.055, "POSIÇÕES OBSERVADAS", shot["contextual_xg"]),
        (.362, "SIMULAÇÃO CONDICIONAL AO MODELO", move["contextual_xg"]),
    ]):
        text(fig, x, .717, label, 11, MUTED, True)
        text(fig, x, .660, f"{xg(probability)}  xG", 25, LIME if index else WHITE, True)
        ax = pitch(fig, [x, .281, .284, .327], limits)
        freeze_frame(ax, shot, move if index else None)

    text(fig, .681, .717, "JOGADOR DESLOCADO", 11, MUTED, True)
    text(fig, .681, .675, fill(move["player"], 34), 14, bold=True)
    text(fig, .681, .614, f"{num(move['delta_pp'], 2, signed=True)} pp", 28, LIME, True)
    text(fig, .681, .568, f"{num(move['displacement_m'], 1)} m de deslocamento", 13, WHITE)
    start, end = metric(move["from_xy"]), metric(move["to_xy"])
    cx, cy = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    radius = max(1, move["displacement_m"]) * .85
    detail = pitch(fig, [.681, .304, .116, .225],
                   ((cx - radius, cx + radius), (cy - radius, cy + radius)))
    movement(detail, move, enlarged=True)
    text(fig, .800, .47, "Detalhe ampliado", 11, WHITE, True)
    text(fig, .800, .424, "○  Posição observada", 11, MUTED)
    text(fig, .800, .382, "●  Posição hipotética", 11, LIME)
    text(fig, .055, .242, "MÉTRICAS DEFENSIVAS ALTERADAS", 11, MUTED, True)
    for i, (key, change) in enumerate(move["changed_metrics"].items()):
        label, unit, digits = METRICS[key]
        value = f"{num(change['before'], digits)}{unit} → {num(change['after'], digits)}{unit}"
        text(fig, .055, .204 - i * .034, f"{label}   {value}", 12, WHITE, True)
    text(fig, .49, .196, fill(move["explanation"], 76), 11, MUTED, linespacing=1.5)
    legend(fig, .097)
    text(fig, .945, .039, "A contagem no corredor pode mudar abruptamente na borda.",
         10, MUTED, ha="right")
    return fig


def match_analytics(report, matchup):
    shots = report["shots"]
    relevant = sum(shot["selected"] is not None for shot in shots)
    fig = slide("Análise da partida", matchup,
                "Mapa de finalizações analisadas · as duas equipes atacam para a direita")
    ax = pitch(fig, [.055, .153, .60, .56], ((-2, 109), (-2, 70)))
    for shot in shots:
        selected = shot["selected"] is not None
        goal = shot["outcome"] == "Goal"
        ax.scatter(*metric(shot["location"]), c=LIME if selected else "#97aebd",
                   marker="D" if goal else "o", s=85 if goal else 52,
                   edgecolor=BG, lw=.8, zorder=4 if goal else 3)
    for i, (label, value) in enumerate([
        ("FINALIZAÇÕES ANALISADAS", len(shots)),
        ("COM CENÁRIO RELEVANTE", relevant),
        ("SEM CENÁRIO RELEVANTE", len(shots) - relevant),
        ("GOLS NO RECORTE", sum(shot["outcome"] == "Goal" for shot in shots)),
    ]):
        y = .688 - i * .129
        text(fig, .708, y, label, 12, MUTED, True)
        text(fig, .708, y - .050, str(value), 29, LIME if i == 1 else WHITE, True)
    text(fig, .055, .113, "●", 14, LIME)
    text(fig, .075, .113, "Com cenário relevante", 11, MUTED)
    text(fig, .255, .113, "●", 14, "#97aebd")
    text(fig, .275, .113, "Sem cenário relevante", 11, MUTED)
    text(fig, .455, .113, "◆", 13, WHITE)
    text(fig, .475, .113, "Gol", 11, MUTED)
    threshold = report["selection"]["min_abs_delta_pp"]
    text(fig, .708, .134, f"Limiar editorial   |variação de xG| ≥ {num(threshold, 0)} pp", 11, MUTED)
    return fig


def save(fig, directory, name):
    for extension in ("png", "svg"):
        metadata = {"Date": None} if extension == "svg" else None
        fig.savefig(directory / f"{name}.{extension}", dpi=240, metadata=metadata)
    plt.close(fig)


def render(report, directory):
    directory.mkdir(parents=True, exist_ok=True)
    matchup = " × ".join("França" if team == "France" else team for team in report.get("teams", [])) or f"Partida {report['match_id']}"
    save(match_analytics(report, matchup), directory, "match-analytics")
    shots = {shot["id"]: shot for shot in report["shots"]}
    ids = [key for key in PRIORITY if key in shots] or report["highlight_ids"]
    for key in ids:
        shot = shots[key]
        name = PRIORITY.get(key, key)
        save(shot_analysis(shot, matchup), directory, f"shot-{name}")
        if shot["selected"]:
            save(what_if(shot, matchup), directory, f"what-if-{name}")


def main():
    parser = argparse.ArgumentParser(description="Gera os gráficos estáticos do LiveMotion.")
    parser.add_argument("--input", type=Path, default=Path("outputs/replays.json"))
    parser.add_argument("--out", type=Path, default=Path("outputs/figures"))
    args = parser.parse_args()
    render(json.loads(args.input.read_text(encoding="utf-8")), args.out)


if __name__ == "__main__":
    main()
