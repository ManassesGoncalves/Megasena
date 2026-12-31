"""Análises exploratórias avançadas: matriz de coocorrência 60x60 e agrupamentos PCA/K-Means."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from mega_analytics.combinatorics import pair_cooccurrence_probability
from mega_analytics.config import DRAW_SIZE, TOTAL_BALLS


def compute_cooccurrence_matrix(contests: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcula matriz simétrica 60x60 de coocorrências observadas e desvio vs esperado."""
    n = len(contests)
    mat = np.zeros((TOTAL_BALLS, TOTAL_BALLS), dtype=np.int32)
    for c in contests:
        balls = [int(c["d1"]) - 1, int(c["d2"]) - 1, int(c["d3"]) - 1, int(c["d4"]) - 1, int(c["d5"]) - 1, int(c["d6"]) - 1]
        for i in range(DRAW_SIZE):
            bi = balls[i]
            mat[bi, bi] += 1
            for j in range(i + 1, DRAW_SIZE):
                bj = balls[j]
                mat[bi, bj] += 1
                mat[bj, bi] += 1

    expected_pair = n * pair_cooccurrence_probability()
    # Matriz de desvios fora da diagonal (diagonal zerada para leitura visual do heatmap)
    dev_matrix = np.zeros((TOTAL_BALLS, TOTAL_BALLS), dtype=np.float64)
    for i in range(TOTAL_BALLS):
        for j in range(TOTAL_BALLS):
            if i != j:
                dev_matrix[i, j] = round(float(mat[i, j] - expected_pair), 2)

    labels = [f"{i:02d}" for i in range(1, TOTAL_BALLS + 1)]
    return {
        "n_concursos": n,
        "expected_pair": round(expected_pair, 3),
        "labels": labels,
        "counts": mat.tolist(),
        "deviation_off_diagonal": dev_matrix.tolist(),
    }


def compute_exploratory_clusters(
    contests: list[dict[str, Any]],
    n_clusters: int = 4,
    sample_limit: int = 600,
) -> dict[str, Any]:
    """Agrupamento exploratório (PCA + K-Means) de concursos usando features estruturais.

    Apenas para visualização e exploração descritiva — NÃO possui valor preditivo.
    """
    n = len(contests)
    if n < 20:
        return {"insufficient_data": True}

    features = []
    meta = []
    for c in contests:
        balls = [int(c["d1"]), int(c["d2"]), int(c["d3"]), int(c["d4"]), int(c["d5"]), int(c["d6"])]
        diffs = [balls[i] - balls[i - 1] for i in range(1, DRAW_SIZE)]
        consec = sum(1 for d in diffs if d == 1)
        span = balls[-1] - balls[0]
        mean_gap = sum(diffs) / (DRAW_SIZE - 1)
        features.append([int(c["soma"]), int(c["pares"]), span, consec, mean_gap])
        meta.append(
            {
                "numero": int(c["numero"]),
                "data": c["data_apuracao"],
                "dezenas": balls,
                "soma": int(c["soma"]),
                "pares": int(c["pares"]),
                "is_virada": bool(c.get("is_mega_da_virada")),
            }
        )

    X = np.array(features, dtype=np.float64)
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)

    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(Xs)

    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(Xs)

    cluster_summaries = []
    for k in range(n_clusters):
        mask = labels == k
        cluster_summaries.append(
            {
                "cluster": k,
                "count": int(np.sum(mask)),
                "soma_media": round(float(np.mean(X[mask, 0])), 2),
                "pares_medio": round(float(np.mean(X[mask, 1])), 2),
                "amplitude_media": round(float(np.mean(X[mask, 2])), 2),
                "consecutivos_medio": round(float(np.mean(X[mask, 3])), 3),
            }
        )

    # Inclui sempre todas as edições da Mega da Virada + últimos concursos regulares
    indices_vir = [i for i, m in enumerate(meta) if m["is_virada"]]
    indices_reg = [i for i, m in enumerate(meta) if not m["is_virada"]]
    if len(indices_reg) > sample_limit:
        indices_reg = indices_reg[-sample_limit:]
    selected = sorted(set(indices_vir + indices_reg))

    points = [
        {
            "numero": meta[i]["numero"],
            "data": meta[i]["data"],
            "dezenas": meta[i]["dezenas"],
            "soma": meta[i]["soma"],
            "pares": meta[i]["pares"],
            "is_virada": meta[i]["is_virada"],
            "cluster": int(labels[i]),
            "pc1": round(float(coords[i, 0]), 4),
            "pc2": round(float(coords[i, 1]), 4),
        }
        for i in selected
    ]

    return {
        "disclaimer": (
            "Análise exploratória puramente descritiva (PCA + K-Means sobre soma, paridade, "
            "amplitude e consecutivos). Clusters refletem apenas a geometria das combinações "
            "sorteadas, sem capacidade de previsão."
        ),
        "n_total": n,
        "n_plotted": len(points),
        "explained_variance_ratio": [round(float(x), 4) for x in pca.explained_variance_ratio_],
        "clusters": cluster_summaries,
        "points": points,
    }
