"""Pomocne funkcie pre max-plus algebru: parsovanie vstupu, formatovanie
a referencne riesenie v numpy (pouziva sa iba ked MATLAB nie je k dispozicii).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

EPS_TOKENS = {"e", "eps", "ε", "-inf", "-∞", ""}


def parse_cell(text: str) -> float:
    """Prevedie text bunky na cislo. 'e', 'ε', '-inf' alebo prazdna bunka = -Inf."""
    t = text.strip().lower().replace(",", ".")
    if t in EPS_TOKENS:
        return -math.inf
    return float(t)


def fmt(v: float) -> str:
    if v == -math.inf:
        return "ε"
    if v == math.inf:
        return "+∞"
    if float(v).is_integer():
        return str(int(v))
    return f"{v:.4g}"


def fmt_matrix(M: np.ndarray) -> str:
    M = np.atleast_2d(M)
    cells = [[fmt(v) for v in row] for row in M]
    w = max(len(c) for row in cells for c in row)
    return "\n".join("  ".join(c.rjust(w) for c in row) for row in cells)


@dataclass
class Result:
    Ap: np.ndarray
    x: np.ndarray
    Ax: np.ndarray
    C: np.ndarray
    reachable: bool
    mu: float
    x_cheb: np.ndarray
    Ax_cheb: np.ndarray
    trajectory: np.ndarray        # n x (p+1)
    trajectory_cheb: np.ndarray   # n x (p+1)
    source: str = "MATLAB"


# ---------------------------------------------------------------------------
# Referencna implementacia (rovnaky algoritmus ako matlab/solve_dds.m)
# ---------------------------------------------------------------------------

def _mp_mult(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore"):
        S = X[:, :, None] + Y[None, :, :]
    S[np.isnan(S)] = -np.inf  # epsilon (x) +Inf = epsilon
    return S.max(axis=1)


def solve_reference(A: np.ndarray, C: np.ndarray, p: int) -> Result:
    A = np.asarray(A, dtype=float)
    C = np.asarray(C, dtype=float).reshape(-1, 1)
    Ap = A.copy()
    for _ in range(p - 1):
        Ap = _mp_mult(Ap, A)
    with np.errstate(invalid="ignore"):
        x = np.min(C - Ap, axis=0).reshape(-1, 1)
    Ax = _mp_mult(Ap, x)
    reachable = bool(np.all(np.abs(Ax - C) <= 1e-9))
    d = (C - Ax).ravel()
    d = d[np.isfinite(d)]
    mu = 0.0 if reachable else (float(d.max()) / 2 if d.size else math.inf)
    x_cheb = x + mu
    Ax_cheb = _mp_mult(Ap, x_cheb)

    def traj(x0):
        T = [x0]
        for _ in range(p):
            T.append(_mp_mult(A, T[-1]))
        return np.hstack(T)

    return Result(Ap, x, Ax, C, reachable, mu, x_cheb, Ax_cheb,
                  traj(x), traj(x_cheb), source="Python (referencne)")


# ---------------------------------------------------------------------------
# Pomocne vypocty pre pokrocile zobrazenie (krokovanie, kriticke hrany)
# ---------------------------------------------------------------------------

def mp_mult(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Max-plus sucin (verejna verzia pre GUI)."""
    return _mp_mult(np.atleast_2d(X), np.atleast_2d(Y))


def powers(A: np.ndarray, p: int) -> list[np.ndarray]:
    """Zoznam [A^1, A^2, ..., A^p]."""
    out = [np.asarray(A, dtype=float)]
    for _ in range(p - 1):
        out.append(_mp_mult(out[-1], out[0]))
    return out


def argmin_principal(Ap: np.ndarray, C: np.ndarray) -> list[list[int]]:
    """Pre kazde j indexy i, v ktorych sa dosahuje min_i (C_i - (A^p)_ij)."""
    C = np.asarray(C, dtype=float).reshape(-1, 1)
    with np.errstate(invalid="ignore"):
        D = C - Ap
    out = []
    for j in range(Ap.shape[1]):
        col = D[:, j]
        m = col.min()
        out.append([i for i in range(len(col)) if np.isfinite(m) and abs(col[i] - m) <= 1e-9])
    return out


def critical_edges(A: np.ndarray, x_prev: np.ndarray) -> set[tuple[int, int]]:
    """Hrany j -> i (0-indexovane), na ktorych sa dosahuje
    max_j (a_ij + x_prev_j) v kroku x(k) = A (x) x(k-1)."""
    A = np.asarray(A, dtype=float)
    x_prev = np.asarray(x_prev, dtype=float).ravel()
    with np.errstate(invalid="ignore"):
        S = A + x_prev[None, :]
    S[np.isnan(S)] = -np.inf
    res = set()
    for i in range(A.shape[0]):
        m = S[i].max()
        if not np.isfinite(m):
            continue
        for j in range(A.shape[1]):
            if np.isfinite(A[i, j]) and abs(S[i, j] - m) <= 1e-9:
                res.add((j, i))
    return res


def to_latex(M: np.ndarray) -> str:
    """Matica v tvare LaTeX pmatrix (ε = \\varepsilon)."""
    M = np.atleast_2d(M)
    def cell(v):
        if v == -math.inf:
            return r"\varepsilon"
        if v == math.inf:
            return r"+\infty"
        return fmt(v)
    rows = [" & ".join(cell(v) for v in row) for row in M]
    return "\\begin{pmatrix}\n  " + " \\\\\n  ".join(rows) + "\n\\end{pmatrix}"
