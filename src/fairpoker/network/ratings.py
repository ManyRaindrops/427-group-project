"""Skill ratings (PageRank on money flow) and exposure measures (centrality, hands played)."""
from collections import defaultdict

import networkx as nx
import numpy as np
import pandas as pd

from fairpoker.hands.records import HandRecord
from fairpoker.network.graphs import build_coplay_graph, build_money_flow_graph


def add_retention_loops(money: nx.DiGraph) -> nx.DiGraph:
    """Copy of the money graph where each player also has a self-loop worth the money they won.

    Plain PageRank makes a node pass on all of its rank through its out-edges, however small its
    losses are: a big winner who lost 5 bb to one player would hand that player nearly all its
    rank. With the loop, a player passes on rank only in proportion to losses / (losses + wins).
    In the bot experiment this raised the Spearman correlation with true skill from 0.32 to 0.63
    at ~1,000 hands per player (docs/methodology.md).
    """
    graph = money.copy()
    for player in money.nodes:
        won = sum(weight for _, _, weight in money.in_edges(player, data="weight"))
        if won > 0:
            graph.add_edge(player, player, weight=won)
    return graph


PAGERANK_TOLERANCE = 1e-12  # stop when total change in one update is below this
PAGERANK_MAX_STEPS = 10_000  # safety cap; small graphs converge in well under 200 steps


def compute_scaled_pagerank(graph: nx.DiGraph, scaling: float) -> pd.Series:
    """The Scaled PageRank Update Rule from the lectures (Easley & Kleinberg ch. 14), on a weighted graph.

    Basic rule: each node passes its PageRank along its out-links, split by edge weight (the lecture's
    unweighted graph is the case of equal weights); a node with no out-links passes it to itself.
    Scaled rule: apply the basic rule, multiply every value by s, and give (1 - s) / n to every node.
    Repeated until the values stop changing (the equilibrium the lecture describes).
    """
    nodes = list(graph.nodes)
    position = {node: i for i, node in enumerate(nodes)}
    count = len(nodes)
    flow = np.zeros((count, count))
    for i, node in enumerate(nodes):
        out_edges = [(position[target], weight) for _, target, weight in graph.out_edges(node, data="weight", default=1.0)]
        total = sum(weight for _, weight in out_edges)
        if total <= 0:
            flow[i, i] = 1.0
            continue
        for j, weight in out_edges:
            flow[i, j] += weight / total
    rank = np.full(count, 1.0 / count)
    for _ in range(PAGERANK_MAX_STEPS):
        updated = scaling * (flow.T @ rank) + (1.0 - scaling) / count
        converged = np.abs(updated - rank).sum() < PAGERANK_TOLERANCE
        rank = updated
        if converged:
            break
    return pd.Series(rank, index=nodes)


def compute_pagerank(money: nx.DiGraph, scaling: float) -> pd.Series:
    """Scaled PageRank of the money-flow graph with retention loops."""
    return compute_scaled_pagerank(add_retention_loops(money), scaling)


def compute_pagerank_skill(money: nx.DiGraph, scaling: float) -> pd.Series:
    """Skill z-score per player: standardized log PageRank of the money-flow graph.

    Money flows loser -> winner, so rank pools at players who win, and beating a player who
    wins themselves counts more than beating someone who loses to everyone.
    """
    log_rank = np.log(compute_pagerank(money, scaling))
    std = log_rank.std(ddof=0)
    return (log_rank - log_rank.mean()) / std if std > 0 else log_rank * 0.0


def rate_players(records: list[HandRecord], scaling: float) -> pd.Series:
    """Convenience: build the money-flow graph from records and return skill z-scores."""
    return compute_pagerank_skill(build_money_flow_graph(records), scaling)


def compute_win_rates(records: list[HandRecord]) -> pd.DataFrame:
    """Hands played and raw win rate (big blinds per 100 hands) per player."""
    hands: dict[str, int] = defaultdict(int)
    total_bb: dict[str, float] = defaultdict(float)
    for record in records:
        for player, net in zip(record.players, record.net_bb):
            hands[player] += 1
            total_bb[player] += net
    return pd.DataFrame({"hands": pd.Series(hands), "bb_per_100": pd.Series({p: 100 * total_bb[p] / hands[p] for p in hands})})


def summarize_players(records: list[HandRecord], scaling: float) -> pd.DataFrame:
    """One row per player: PageRank, skill z-score, win rate, and how widely they were exposed."""
    coplay = build_coplay_graph(records)
    money = build_money_flow_graph(records)
    table = compute_win_rates(records)
    table["pagerank"] = compute_pagerank(money, scaling)
    table["skill_z"] = compute_pagerank_skill(money, scaling)
    table["opponents_faced"] = pd.Series(dict(coplay.degree()))
    table["degree_centrality"] = pd.Series(nx.degree_centrality(coplay))
    return table.sort_values("skill_z", ascending=False)
