"""Static PNG figures for the slides, drawn as Byzantine-tech plates.

Look: a deep lapis or emerald panel (matching the slide it sits on), ivory ink, monospaced labels,
thin lines, and one signal colour per figure.
Colour has a fixed meaning in every figure:
- gold    = our method or the payoff (PageRank seating, PageRank rating, sharks' winnings)
- sky     = data or the baseline it is compared with (random seating, raw win rate, fish)
- emerald = the validated ideal (oracle seating)
Every function takes data and the one output path it writes.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyArrowPatch

INK, SOFT = "#f6f0dc", "#b9b29a"


@dataclass(frozen=True, slots=True)
class Panel:
    """Background of a figure. Each figure is drawn once per panel so it matches its slide."""
    name: str
    bg: str
    grid: str
    dim: str


PANELS = (Panel("lapis", "#0c1c42", "#23366b", "#5d6b8f"), Panel("emerald", "#0b2e22", "#1d5640", "#4f7a68"))
GOLD, SKY, EMERALD = "#d4af37", "#8ec5ff", "#3fbf8f"
TIER_COLOR = {"shark": GOLD, "regular": SOFT, "fish": SKY}
FONT = "DejaVu Sans Mono"
DPI = 200

plt.rcParams.update({"font.family": FONT, "font.size": 9, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT})

# Policy roles: which seating policy plays which part in a figure (keys of the roles mapping).
BASELINE, METHOD, ORACLE, PENALTY = "baseline", "method", "oracle", "penalty"
ROLE_COLOR = {BASELINE: SKY, METHOD: GOLD, ORACLE: EMERALD, PENALTY: SKY}
# Words the audience sees for each policy; they match the slide text, not the code names.
ROLE_LABEL = {BASELINE: "random seats", METHOD: "seated by score", ORACLE: "seated by true skill", PENALTY: "random + penalty"}


def _plate(width: float, height: float, panel: Panel, axis: bool = True) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=(width, height), facecolor=panel.bg)
    ax.set_facecolor(panel.bg)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(panel.grid)
    ax.tick_params(length=0, labelsize=8)
    if not axis:
        ax.axis("off")
    return fig, ax


def _save(fig: plt.Figure, path: Path, panel: Panel) -> Path:
    fig.tight_layout()
    fig.savefig(path, dpi=DPI, facecolor=panel.bg)
    plt.close(fig)
    return path


def _note(ax: plt.Axes, x: float, y: float, text: str, color: str = SOFT, **kwargs) -> None:
    ax.text(x, y, text, transform=ax.transAxes, fontsize=7.5, color=color, **kwargs)


def _tier_key(ax: plt.Axes) -> None:
    for i, (tier, color) in enumerate(TIER_COLOR.items()):
        _note(ax, 0.0 + i * 0.14, 1.0, f"● {tier}", color=color, va="top")


def plot_coplay_network(coplay: nx.Graph, players: pd.DataFrame, path: Path, panel: Panel) -> Path:
    """Who sat with whom. Ring size = hands played, ring colour = skill tier, line strength = hands shared."""
    fig, ax = _plate(6.3, 4.2, panel, axis=False)
    layout = nx.spring_layout(coplay, weight="weight", seed=7, k=1.3)
    weights = np.array([d["weight"] for _, _, d in coplay.edges(data=True)], dtype=float)
    share = weights / weights.max()
    nx.draw_networkx_edges(coplay, layout, ax=ax, width=0.3 + 2.2 * share, edge_color=[to_rgba(SKY, 0.08 + 0.45 * s) for s in share])
    nodes = list(coplay.nodes())
    colors = [TIER_COLOR[players.loc[n, "tier"]] for n in nodes]
    nx.draw_networkx_nodes(coplay, layout, ax=ax, nodelist=nodes, node_size=[30 + players.loc[n, "hands"] / 16 for n in nodes], node_color=[to_rgba(c, 0.22) for c in colors], edgecolors=colors, linewidths=1.4)
    for n in nodes:
        x, y = layout[n]
        ax.text(x, y - 0.11, n, fontsize=7, color=INK, ha="center", va="top")
    ax.margins(x=0.06, y=0.14)
    _tier_key(ax)
    _note(ax, 0.0, 0.0, "ring = hands played · line = hands shared", va="bottom")
    return _save(fig, path, panel)


def plot_money_flow(money: nx.DiGraph, players: pd.DataFrame, path: Path, top_edges: int, panel: Panel) -> Path:
    """Largest net money flows as arcs around a ring ordered by skill. Gold arcs feed a shark."""
    fig, ax = _plate(6.3, 4.2, panel, axis=False)
    order = sorted(money.nodes(), key=lambda n: -players.loc[n, "skill_z"])
    angles = {n: np.pi / 2 - 2 * np.pi * i / len(order) for i, n in enumerate(order)}
    pos = {n: (np.cos(a), np.sin(a)) for n, a in angles.items()}
    edges = sorted(money.edges(data=True), key=lambda e: e[2]["weight"], reverse=True)[:top_edges]
    max_weight = max(d["weight"] for _, _, d in edges)
    for loser, winner, d in edges:
        strength = d["weight"] / max_weight
        color = GOLD if players.loc[winner, "tier"] == "shark" else SKY
        arc = FancyArrowPatch(pos[loser], pos[winner], connectionstyle="arc3,rad=0.28", arrowstyle="-|>,head_length=3.5,head_width=2", linewidth=0.4 + 3.2 * strength, color=to_rgba(color, (0.5 if color == GOLD else 0.3) + 0.5 * strength), shrinkA=7, shrinkB=7)
        ax.add_patch(arc)
    for n in order:
        x, y = pos[n]
        ax.scatter([x], [y], s=46, color=to_rgba(TIER_COLOR[players.loc[n, "tier"]], 0.25), edgecolors=TIER_COLOR[players.loc[n, "tier"]], linewidths=1.3, zorder=3)
        ax.text(1.17 * x, 1.17 * y, f"{n} {players.loc[n, 'skill_z']:+.1f}", fontsize=7, color=INK, ha="left" if x > 0.05 else "right" if x < -0.05 else "center", va="center")
    ax.set_xlim(-1.75, 1.75)
    ax.set_ylim(-1.3, 1.3)
    ax.set_aspect("equal")
    _tier_key(ax)
    _note(ax, 0.0, 0.0, f"top {top_edges} net flows, loser → winner · width = big blinds", va="bottom")
    return _save(fig, path, panel)


def plot_rank_shift(players: pd.DataFrame, path: Path, highlight: str, panel: Panel) -> Path:
    """Slope chart: each player's rank by raw win rate (left) against rank by PageRank skill (right)."""
    fig, ax = _plate(6.6, 4.24, panel, axis=False)
    by_rate = players["bb_per_100"].rank(ascending=False, method="first")
    by_skill = players["skill_z"].rank(ascending=False, method="first")
    for name in players.index:
        is_focus = name == highlight
        color, alpha, width = (GOLD, 1.0, 2.4) if is_focus else (SOFT, 0.35, 1.0)
        ax.plot([0, 1], [by_rate[name], by_skill[name]], color=color, alpha=alpha, linewidth=width, zorder=3 if is_focus else 2)
        ax.scatter([0, 1], [by_rate[name], by_skill[name]], s=14, color=color, alpha=max(alpha, 0.6), zorder=4)
        label_color = GOLD if is_focus else INK
        ax.text(-0.04, by_rate[name], f"{name}  {players.loc[name, 'bb_per_100']:+.1f}", ha="right", va="center", fontsize=7.5, color=label_color)
        ax.text(1.04, by_skill[name], f"{players.loc[name, 'skill_z']:+.2f}  {name}", ha="left", va="center", fontsize=7.5, color=label_color)
    ax.text(-0.04, 0.0, "WIN RATE  big blinds / 100 hands", ha="right", va="bottom", fontsize=7.5, color=SKY)
    ax.text(1.04, 0.0, "PAGERANK SCORE  0 = average", ha="left", va="bottom", fontsize=7.5, color=GOLD)
    ax.set_xlim(-0.75, 1.75)
    ax.set_ylim(len(players) + 1.4, -0.4)
    shift = int(by_rate[highlight] - by_skill[highlight])
    _note(ax, 0.5, 0.0, f"{highlight}: rank {int(by_rate[highlight])} → {int(by_skill[highlight])} ({shift:+d})", color=GOLD, ha="center", va="bottom")
    return _save(fig, path, panel)


def plot_fairness_examples(players: pd.DataFrame, sessions: pd.DataFrame, path: Path, panel: Panel) -> Path:
    """The least fair and the fairest real table on one skill axis, with each table's spread marked."""
    fig, ax = _plate(11.0, 2.64, panel)
    picks = [sessions.loc[sessions["fairness"].idxmin()], sessions.loc[sessions["fairness"].idxmax()]]
    labels = ["least fair table", "fairest table"]
    for row_index, (session, label) in enumerate(zip(picks, labels)):
        y = 1 - row_index
        names = [name.strip() for name in session["players"].split(",")]
        skills = players.loc[names, "skill_z"]
        mean, std = skills.mean(), skills.std(ddof=0)
        ax.plot([mean - std, mean + std], [y, y], color=GOLD, linewidth=1.2, solid_capstyle="butt")
        ax.plot([mean - std, mean - std], [y - 0.16, y + 0.16], color=GOLD, linewidth=1)
        ax.plot([mean + std, mean + std], [y - 0.16, y + 0.16], color=GOLD, linewidth=1)
        ax.axhline(y, color=panel.grid, linewidth=0.6, zorder=0)
        for k, name in enumerate(sorted(names, key=lambda n: players.loc[n, "skill_z"])):
            color = TIER_COLOR[players.loc[name, "tier"]]
            ax.scatter([players.loc[name, "skill_z"]], [y], s=60, color=to_rgba(color, 0.25), edgecolors=color, linewidths=1.3, zorder=3)
            ax.text(players.loc[name, "skill_z"], y + (0.22 if k % 2 == 0 else -0.22), name, ha="center", va="bottom" if k % 2 == 0 else "top", fontsize=7.5, color=INK)
        ax.text(-2.75, y, label, ha="left", va="center", fontsize=8, color=SOFT)
        ax.text(2.55, y, f"σ {std:.2f}   F = {session['fairness']:.1f}", ha="right", va="center", fontsize=9, color=GOLD)
    ax.set_xlim(-2.8, 2.6)
    ax.set_ylim(-0.6, 1.6)
    ax.set_yticks([])
    ax.set_xticks(np.arange(-2, 3, 1))
    ax.set_xlabel("PageRank score (0 = average player)", fontsize=8)
    return _save(fig, path, panel)


def plot_tier_shift(summary: pd.DataFrame, tiers: list[str], roles: Mapping[str, str], path: Path, panel: Panel) -> Path:
    """Arrow chart: each tier's win rate moving from random seating (sky) to PageRank seating (gold)."""
    fig, ax = _plate(7.3, 4.1, panel)
    value = lambda tier, role: summary[(summary["tier"] == tier) & (summary["policy"] == roles[role])]["bb_per_100"].iloc[0]
    for row, tier in enumerate(tiers):
        y = len(tiers) - 1 - row
        start, end = value(tier, BASELINE), value(tier, METHOD)
        ax.axhline(y, color=panel.grid, linewidth=0.6, zorder=0)
        ax.add_patch(FancyArrowPatch((start, y), (end, y), arrowstyle="-|>,head_length=6,head_width=3.5", color=GOLD, linewidth=1.6, shrinkA=6, shrinkB=6, zorder=2))
        ax.scatter([value(tier, PENALTY)], [y], s=50, facecolors="none", edgecolors=to_rgba(SKY, 0.7), linewidths=1.1, zorder=3)
        ax.scatter([start], [y], s=70, color=SKY, zorder=4)
        ax.scatter([end], [y], s=70, color=GOLD, zorder=4)
        ax.scatter([value(tier, ORACLE)], [y], s=55, marker="D", color=EMERALD, zorder=4)
        ax.text(start, y + 0.2, f"{start:+.0f}", ha="center", fontsize=8, color=SKY)
        ax.text(end, y - 0.3, f"{end:+.0f}", ha="center", fontsize=8, color=GOLD)
        ax.text(-430, y, tier.upper(), ha="left", va="center", fontsize=9, color=INK)
        if start < 0:
            ax.text((start + end) / 2, y + 0.38, f"{1 - end / start:.0%} less lost", ha="center", fontsize=9, color=GOLD)
    ax.axvline(0, color=panel.dim, linewidth=0.8, zorder=1)
    ax.set_xlim(-440, 260)
    ax.set_ylim(-0.7, len(tiers) - 0.2)
    ax.set_yticks([])
    ax.set_xlabel("win rate, big blinds per 100 hands", fontsize=8)
    keys = [("●", SKY, ROLE_LABEL[BASELINE]), ("●", GOLD, ROLE_LABEL[METHOD]), ("◆", EMERALD, ROLE_LABEL[ORACLE]), ("○", SKY, ROLE_LABEL[PENALTY])]
    for i, (mark, color, name) in enumerate(keys):
        _note(ax, 0.02 + i * 0.245, 1.02, f"{mark} {name}", color=color, va="bottom")
    return _save(fig, path, panel)


def plot_fairness_strip(tables: pd.DataFrame, roles: Mapping[str, str], path: Path, seed: int, panel: Panel) -> Path:
    """Every evaluation table's true Fairness Score as a dot, one strip per seating policy, median marked."""
    fig, ax = _plate(6.4, 3.86, panel)
    rng = np.random.default_rng(seed)
    shown = [BASELINE, METHOD, ORACLE]
    for row, role in enumerate(shown):
        y = len(shown) - 1 - row
        scores = tables.loc[tables["policy"] == roles[role], "fairness_true"].to_numpy()
        ax.scatter(scores, y + rng.uniform(-0.28, 0.28, len(scores)), s=9, color=to_rgba(ROLE_COLOR[role], 0.55), linewidths=0)
        median = float(np.median(scores))
        ax.plot([median, median], [y - 0.36, y + 0.36], color=INK, linewidth=1.4)
        ax.text(median, y + 0.42, f"median {median:.0f}", ha="center", fontsize=8, color=INK)
        ax.text(-2, y, ROLE_LABEL[role], ha="right", va="center", fontsize=8, color=ROLE_COLOR[role])
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, len(shown) - 0.3)
    ax.set_yticks([])
    ax.set_xlabel("table Fairness Score (scored with true skill)", fontsize=8)
    return _save(fig, path, panel)


def plot_rating_accuracy(accuracy: pd.DataFrame, path: Path, panel: Panel) -> Path:
    """How well each rating recovers true bot skill as hands pile up; the crossover is marked."""
    fig, ax = _plate(6.4, 3.86, panel)
    hands, rank, rate = accuracy["hands_per_player"], accuracy["pagerank_spearman"], accuracy["winrate_spearman"]
    ax.fill_between(hands, rank, rate, where=rank >= rate, interpolate=True, color=GOLD, alpha=0.22, linewidth=0)
    ax.fill_between(hands, rank, rate, where=rank < rate, interpolate=True, color=SKY, alpha=0.10, linewidth=0)
    ax.plot(hands, rate, color=SKY, linewidth=1.6, marker="o", markersize=4)
    ax.plot(hands, rank, color=GOLD, linewidth=2.2, marker="o", markersize=4)
    gap = (rank - rate).to_numpy()
    flips = np.flatnonzero((gap[:-1] < 0) & (gap[1:] >= 0))
    if flips.size:
        i = flips[-1]
        log_h = np.log(hands.to_numpy())
        cross = float(np.exp(log_h[i] + (log_h[i + 1] - log_h[i]) * -gap[i] / (gap[i + 1] - gap[i])))
        ax.axvline(cross, color=panel.dim, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.text(cross, 0.04, f" PageRank leads after ≈{round(cross, -2):,.0f} hands", fontsize=8, color=INK, va="bottom")
    last = accuracy.iloc[-1]
    ax.text(last["hands_per_player"] * 1.06, last["pagerank_spearman"], f"PageRank {last['pagerank_spearman']:.2f}", fontsize=8, color=GOLD, va="bottom")
    ax.text(last["hands_per_player"] * 1.06, last["winrate_spearman"], f"win rate {last['winrate_spearman']:.2f}", fontsize=8, color=SKY, va="top")
    ax.set_xscale("log")
    ax.set_xticks(hands, [f"{h:,.0f}" for h in hands])
    ax.minorticks_off()
    ax.set_xlim(hands.min() * 0.85, hands.max() * 2.6)
    ax.set_ylim(0, 1.02)
    ax.grid(axis="y", color=panel.grid, linewidth=0.6)
    ax.set_xlabel("hands played per bot (log scale)", fontsize=8)
    ax.set_ylabel("match with true skill (1 = perfect)", fontsize=8)
    return _save(fig, path, panel)
