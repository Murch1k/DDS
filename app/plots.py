"""Grafy pre GUI (matplotlib). Kazda funkcia kresli do danej Figure."""
from __future__ import annotations

import numpy as np
import networkx as nx
from matplotlib.figure import Figure
import matplotlib as mpl

mpl.rcParams.update({"figure.dpi": 100, "font.size": 11, "axes.titlesize": 14, "legend.fontsize": 10.5,
                     "axes.titleweight": "bold", "mathtext.fontset": "dejavusans"})

from maxplus import Result, critical_edges, fmt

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


def _ncol(fig: Figure, items: int, item_px: float = 190) -> int:
    """Pocet stlpcov legendy tak, aby sa zmestila do sirky okna."""
    width_px = fig.get_size_inches()[0] * fig.dpi
    return max(1, min(items, int(width_px // item_px)))


def _color(i: int) -> str:
    return SERIES[i] if i < len(SERIES) else INK2


# ---------------------------------------------------------------------------

def draw_graph(fig: Figure, A: np.ndarray, res: Result | None = None,
               k: int | None = None) -> None:
    """Graf matice: hrana j -> i s vahou a_ij (ak a_ij != epsilon).

    Ak je zadany vysledok `res` a etapa `k` (1..p), zvyraznia sa kriticke
    hrany, t.j. tie, na ktorych sa dosahuje maximum v x(k) = A (x) x(k-1).
    """
    fig.clear()
    fig.set_layout_engine("none")
    ax = fig.add_subplot(111)
    ax.set_axis_off()
    n = A.shape[0]
    crit: set[tuple[int, int]] = set()
    if res is not None and k is not None and 1 <= k < res.trajectory.shape[1]:
        crit = critical_edges(A, res.trajectory[:, k - 1])
    G = nx.DiGraph()
    G.add_nodes_from(range(1, n + 1))
    loops: dict[int, float] = {}
    for i in range(n):
        for j in range(n):
            if np.isfinite(A[i, j]):
                if i == j:
                    loops[i + 1] = A[i, j]
                else:
                    G.add_edge(j + 1, i + 1, w=A[i, j], crit=(j, i) in crit)

    pos = nx.circular_layout(G)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=SERIES[0],
                           node_size=1300, edgecolors="white", linewidths=2)
    nx.draw_networkx_labels(G, pos, ax=ax, font_color="white", font_weight="bold",
                            font_size=14)
    normal = [(u, v) for u, v, d in G.edges(data=True) if not d["crit"]]
    hot = [(u, v) for u, v, d in G.edges(data=True) if d["crit"]]
    style = dict(ax=ax, arrowsize=16, node_size=1300, connectionstyle="arc3,rad=0.15")
    nx.draw_networkx_edges(G, pos, edgelist=normal, edge_color=AXIS if crit else INK2,
                           width=1.5, **style)
    if hot:
        nx.draw_networkx_edges(G, pos, edgelist=hot, edge_color=SERIES[1],
                               width=3.2, **style)
    labels = {(u, v): fmt(d["w"]) for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=labels, ax=ax,
                                 font_color=INK, font_size=11,
                                 connectionstyle="arc3,rad=0.15",
                                 bbox=dict(boxstyle="round,pad=0.2",
                                           fc="white", ec="none"))
    # slucky (a_ii) pisem vedla uzla ako "↻ a_ii"
    for v, w in loops.items():
        x, y = pos[v]
        r = float(np.hypot(x, y))
        dx, dy = (x / r * 0.28, y / r * 0.28) if r > 0 else (0.0, 0.28)
        hot_loop = (v - 1, v - 1) in crit
        ax.text(x + dx, y + dy, f"↻ {fmt(w)}", ha="center", va="center",
                color=SERIES[1] if hot_loop else INK, fontsize=12,
                fontweight="bold" if hot_loop else "normal")
    if crit:
        ax.set_title(f"Graf matice A – kritické hrany v etape k = {k}", color=INK)
        ax.text(0.5, -0.02, "oranžová hrana j → i: na nej sa dosahuje max "
                "v  xᵢ(k) = maxⱼ (aᵢⱼ + xⱼ(k−1))", transform=ax.transAxes,
                ha="center", va="top", color=INK2, fontsize=10.5)
    else:
        ax.set_title("Graf matice A  (hrana j → i s váhou aᵢⱼ)", color=INK)
    ax.margins(0.2)
    fig.subplots_adjust(left=0.03, right=0.97, bottom=0.06, top=0.92)


def draw_comparison(fig: Figure, res: Result) -> None:
    """Pozadovane casy C vs. dosiahnute casy A^p (x) x (a Cebysev)."""
    fig.clear()
    fig.set_layout_engine("constrained")
    ax = fig.add_subplot(111)
    _style(ax)
    n = res.C.size
    idx = np.arange(n)
    series = [("požadované C", res.C.ravel()),
              (r"$A^{p} \otimes \bar{x}$ (hlavné riešenie)", res.Ax.ravel())]
    if not res.reachable and np.isfinite(res.mu) and res.mu > 0:
        series.append((r"$A^{p} \otimes (\bar{x} + \mu)$, " + f"μ = {fmt(res.mu)}",
                       res.Ax_cheb.ravel()))
    k = len(series)
    width = 0.8 / k
    for s, (label, vals) in enumerate(series):
        bars = ax.bar(idx + (s - (k - 1) / 2) * width, _finite(vals), width * 0.92,
                      color=_color(s), label=label, edgecolor="white", linewidth=1)
        ax.bar_label(bars, labels=[fmt(v) for v in vals], padding=2,
                     fontsize=9.5, color=INK2)
    ax.set_xticks(idx, [f"stroj {i + 1}" for i in idx])
    ax.set_ylabel("čas ukončenia")
    verdict = "dosiahnuteľné" if res.reachable else "NEdosiahnuteľné"
    ax.set_title(f"Časy ukončenia – C sú {verdict}",
                 color="#0a7d34" if res.reachable else "#c0392b")
    fig.legend(frameon=False, labelcolor=INK2, loc="outside lower center",
               ncol=_ncol(fig, k))


def draw_trajectory(fig: Figure, res: Result) -> None:
    """Priebeh x(k) = A^k (x) x po etapach k = 0..p pre kazdy stroj."""
    fig.clear()
    fig.set_layout_engine("constrained")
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
        ax.plot(ks, T[i], color=c, linewidth=2, marker="o", markersize=5,
                label=f"stroj {i + 1}")
        if show_cheb:
            ax.plot(ks, Tc[i], color=c, linewidth=1.5, linestyle="--", alpha=0.7)
        ax.plot([p], [res.C.ravel()[i]], marker="*", markersize=11, color=c,
                markeredgecolor=INK, linestyle="none")
    ax.plot([], [], marker="*", color=INK2, linestyle="none", markersize=9,
            label="požadované C (etapa p)")
    if show_cheb:
        ax.plot([], [], color=INK2, linestyle="--", label="Čebyševovo riešenie")
    ax.set_xticks(ks)
    ax.set_xlabel("etapa k")
    ax.set_ylabel(r"čas  $x(k) = A^{k} \otimes \bar{x}$")
    ax.set_title("Priebeh projektu po etapách")
    fig.legend(frameon=False, labelcolor=INK2, loc="outside lower center",
               ncol=_ncol(fig, n + 1 + int(show_cheb)))
