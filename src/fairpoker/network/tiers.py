"""Clustering: split players into skill tiers, and find communities of players who sit together."""
import networkx as nx
import numpy as np
import pandas as pd

KMEANS_ITERATIONS = 100  # 1-D k-means converges in a handful of steps; this is a safety cap


def cluster_skill_tiers(skill: pd.Series, tier_count: int) -> pd.Series:
    """1-D k-means on skill. Returns tier rank per player: 0 = strongest tier."""
    values = skill.to_numpy(dtype=float)
    centers = np.quantile(values, np.linspace(0, 1, tier_count + 2)[1:-1])
    for _ in range(KMEANS_ITERATIONS):
        labels = np.argmin(np.abs(values[:, None] - centers[None, :]), axis=1)
        updated = np.array([values[labels == k].mean() if np.any(labels == k) else centers[k] for k in range(tier_count)])
        if np.allclose(updated, centers):
            break
        centers = updated
    rank_of_center = np.argsort(np.argsort(-centers))
    return pd.Series(rank_of_center[labels], index=skill.index)


def name_tier(tier_rank: int, tier_count: int) -> str:
    """Top tier = shark, bottom tier = fish, anything between = regular."""
    if tier_rank == 0:
        return "shark"
    if tier_rank == tier_count - 1:
        return "fish"
    return "regular"


def find_communities_girvan_newman(coplay: nx.Graph, community_count: int) -> list[set[str]]:
    """The Girvan-Newman method as the lectures teach it (Easley & Kleinberg ch. 3).

    Repeatedly remove the edge of highest betweenness, recomputing betweenness after each removal,
    until the graph falls into `community_count` connected components. Betweenness is unweighted,
    as in the lectures; ties are broken by edge name so the result is reproducible.
    """
    graph = nx.Graph(coplay.edges())
    graph.add_nodes_from(coplay.nodes)
    while nx.number_connected_components(graph) < community_count and graph.number_of_edges() > 0:
        betweenness = nx.edge_betweenness_centrality(graph, normalized=False)
        edge = min(betweenness, key=lambda e: (-round(betweenness[e], 9), sorted(e)))
        graph.remove_edge(*edge)
    return sorted((set(component) for component in nx.connected_components(graph)), key=len, reverse=True)
