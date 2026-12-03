"""Grafy pre GUI (matplotlib). Kazda funkcia kresli do danej Figure."""
from __future__ import annotations

import numpy as np
import networkx as nx
from matplotlib.figure import Figure
import matplotlib as mpl

mpl.rcParams.update({"font.size": 9, "axes.titlesize": 11})

from maxplus import Result, fmt

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600",
          "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"


def _style(ax) -> None:
    ax.set_facecolor("white")
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2)
    ax.xaxis.label.set_color(INK2)
    ax.yaxis.label.set_color(INK2)
    ax.title.set_color(INK)


def _finite(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float).copy()
    v[~np.isfinite(v)] = np.nan
    return v


def _color(i: int) -> str:
    return SERIES[i] if i < len(SERIES) else INK2


# ---------------------------------------------------------------------------

def draw_graph(fig: Figure, A: np.ndarray) -> None:
    """Graf matice: hrana j -> i s vahou a_ij (ak a_ij != epsilon)."""
    fig.clear()
    ax = fig.add_subplot(111)
    ax.set_axis_off()
    n = A.shape[0]
    G = nx.DiGraph()
    G.add_nodes_from(range(1, n + 1))
    loops: dict[int, float] = {}
    for i in range(n):
        for j in range(n):
            if np.isfinite(A[i, j]):
                if i == j:
                    loops[i + 1] = A[i, j]
                else:
                    G.add_edge(j + 1, i + 1, w=A[i, j])

    pos = nx.circular_layout(G)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=SERIES[0],
                           node_size=900, edgecolors="white", linewidths=2)
    nx.draw_networkx_labels(G, pos, ax=ax, font_color="white", font_weight="bold")
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color=INK2, width=1.5,
                           arrowsize=16, node_size=900,
                           connectionstyle="arc3,rad=0.15")
    labels = {(u, v): fmt(d["w"]) for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=labels, ax=ax,
                                 font_color=INK, font_size=9,
                                 connectionstyle="arc3,rad=0.15",
                                 bbox=dict(boxstyle="round,pad=0.2",
                                           fc="white", ec="none"))
    # slucky (a_ii) pisem nad uzol ako "↻ a_ii"
    for v, w in loops.items():
        x, y = pos[v]
        r = float(np.hypot(x, y))
        # posun von zo stredu kruhu, aby text neprekryval hrany
        dx, dy = (x / r * 0.28, y / r * 0.28) if r > 0 else (0.0, 0.28)
        ax.text(x + dx, y + dy, f"↻ {fmt(w)}", ha="center", va="center",
                color=INK, fontsize=10)
    ax.set_title("Graf matice A  (hrana j → i s váhou aᵢⱼ)", color=INK)
    ax.margins(0.2)
    fig.subplots_adjust(left=0.03, right=0.97, bottom=0.03, top=0.92)


def draw_comparison(fig: Figure, res: Result) -> None:
    """Pozadovane casy C vs. dosiahnute casy A^p (x) x (a Cebysev)."""
    fig.clear()
    ax = fig.add_subplot(111)
    _style(ax)
    n = res.C.size
    idx = np.arange(n)
    series = [("Požadované C", res.C.ravel()),
              ("A^p ⊗ x̄ (hlavné riešenie)", res.Ax.ravel())]
    if not res.reachable and np.isfinite(res.mu) and res.mu > 0:
        series.append((f"A^p ⊗ (x̄ + μ), μ = {fmt(res.mu)}", res.Ax_cheb.ravel()))
    k = len(series)
    width = 0.8 / k
    for s, (label, vals) in enumerate(series):
        ax.bar(idx + (s - (k - 1) / 2) * width, _finite(vals), width * 0.92,
               color=_color(s), label=label, edgecolor="white", linewidth=1)
    ax.set_xticks(idx, [f"stroj {i + 1}" for i in idx])
    ax.set_ylabel("čas ukončenia")
    verdict = "dosiahnuteľné" if res.reachable else "NEdosiahnuteľné"
    ax.set_title(f"Časy ukončenia – C sú {verdict}")
    ax.legend(frameon=False, labelcolor=INK2, loc="upper center",
              bbox_to_anchor=(0.5, -0.12), ncol=1)
    fig.tight_layout()


def draw_trajectory(fig: Figure, res: Result) -> None:
    """Priebeh x(k) = A^k (x) x po etapach k = 0..p pre kazdy stroj."""
    fig.clear()
    ax = fig.add_subplot(111)
    _style(ax)
    T = _finite(res.trajectory)
    n, cols = T.shape
    p = cols - 1
    ks = np.arange(cols)
    show_cheb = not res.reachable and np.isfinite(res.mu) and res.mu > 0
    Tc = _finite(res.trajectory_cheb)
    for i in range(n):
        c = _color(i)
        ax.plot(ks, T[i], color=c, linewidth=2, marker="o", markersize=7,
                label=f"stroj {i + 1}")
        if show_cheb:
            ax.plot(ks, Tc[i], color=c, linewidth=1.5, linestyle="--", alpha=0.7)
        ax.plot([p], [res.C.ravel()[i]], marker="*", markersize=14, color=c,
                markeredgecolor=INK, linestyle="none")
    ax.plot([], [], marker="*", color=INK2, linestyle="none", markersize=12,
            label="požadované C (etapa p)")
    if show_cheb:
        ax.plot([], [], color=INK2, linestyle="--", label="Čebyševovo riešenie")
    ax.set_xticks(ks)
    ax.set_xlabel("etapa k")
    ax.set_ylabel("čas  x(k) = A^k ⊗ x̄")
    ax.set_title("Priebeh projektu po etapách")
    ax.legend(frameon=False, labelcolor=INK2, loc="upper center",
              bbox_to_anchor=(0.5, -0.15), ncol=3)
    fig.tight_layout()
