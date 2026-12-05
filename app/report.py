"""HTML vystupy pre GUI (vysledky, postup krok za krokom) a export do LaTeXu."""
from __future__ import annotations

import math
from html import escape

import numpy as np

from maxplus import Result, argmin_principal, fmt, powers, to_latex
from style import ACCENT, BAD, BAD_BG, OK, OK_BG, WARN_BG

CSS = """
<style>
body { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-size: 10pt; color: #1f2430; }
h2 { color: #1f2430; font-size: 13pt; margin: 14px 0 6px 0; }
h3 { color: #4a5263; font-size: 11pt; margin: 12px 0 4px 0; }
.muted { color: #7a8294; }
.mono { font-family: Consolas, Menlo, monospace; }
td.h { background: #f0f3f8; color: #6b7385; font-weight: 600; }
</style>
"""


def matrix_html(M, row_labels=None, col_labels=None, hl_rows=(), hl_color=BAD_BG,
                hl_cells=()) -> str:
    """Matica ako HTML tabulka; zvyraznene riadky / bunky."""
    M = np.atleast_2d(M)
    r, c = M.shape
    out = ['<table cellspacing="0" cellpadding="6" border="1" '
           'style="border-color:#e3e6ec; border-collapse:collapse;">']
    if col_labels:
        out.append("<tr>" + ('<td class="h"></td>' if row_labels else "")
                   + "".join(f'<td class="h" align="center">{escape(str(h))}</td>'
                             for h in col_labels) + "</tr>")
    for i in range(r):
        bg = f' bgcolor="{hl_color}"' if i in hl_rows else ""
        row = [f"<tr{bg}>"]
        if row_labels:
            row.append(f'<td class="h" align="center">{escape(str(row_labels[i]))}</td>')
        for j in range(c):
            v = fmt(M[i, j])
            cell_bg = f' bgcolor="{WARN_BG}"' if (i, j) in hl_cells else ""
            row.append(f'<td align="center" width="44"{cell_bg} class="mono">{v}</td>')
        row.append("</tr>")
        out.append("".join(row))
    out.append("</table>")
    return "".join(out)


def _idx(n):
    return [str(i + 1) for i in range(n)]


def banner(res: Result) -> str:
    if res.reachable:
        color, bg, title = OK, OK_BG, "✔  Časy C SÚ dosiahnuteľné"
        sub = "A<sup>p</sup> ⊗ x̄ = C. Hlavné riešenie x̄ udáva najneskoršie možné časy začatia."
    else:
        color, bg, title = BAD, BAD_BG, "✘  Časy C NIE SÚ dosiahnuteľné"
        sub = "A<sup>p</sup> ⊗ x̄ ≠ C. Červené riadky ukazujú stroje, kde sa čas nedosiahne."
    return (f'<table width="100%" cellpadding="12" cellspacing="0" bgcolor="{bg}" '
            f'style="border-left: 6px solid {color};"><tr><td>'
            f'<span style="font-size:15pt; font-weight:700; color:{color};">{title}</span><br>'
            f'<span style="color:#4a5263;">{sub}</span></td></tr></table>')


def side_by_side(*blocks: tuple[str, str]) -> str:
    """Viac matic vedla seba: [(nadpis, html), ...]."""
    cells = "".join(f'<td valign="top" style="padding-right:22px;"><h3>{t}</h3>{h}</td>'
                    for t, h in blocks)
    return f'<table cellspacing="0" cellpadding="0"><tr>{cells}</tr></table>'


def results_html(A: np.ndarray, p: int, res: Result) -> str:
    n = A.shape[0]
    idx = _idx(n)
    bad = {i for i in range(n) if abs(res.Ax[i, 0] - res.C[i, 0]) > 1e-9}
    vec = lambda v, hl=(): matrix_html(np.asarray(v).reshape(-1, 1), idx, None, hl)
    parts = [CSS, banner(res),
             f'<p class="muted">Solver: {escape(res.source)} &nbsp;·&nbsp; n = {n}, p = {p}</p>',
             side_by_side(("Matica A", matrix_html(A, idx, idx)),
                          (f"A<sup>{p}</sup>", matrix_html(res.Ap, idx, idx))),
             side_by_side(("Požadované C", vec(res.C, bad)),
                          ("Hlavné riešenie x̄", vec(res.x)),
                          (f"A<sup>{p}</sup> ⊗ x̄", vec(res.Ax, bad)))]
    parts.append('<p class="muted">x̄<sub>j</sub> = min<sub>i</sub> (C<sub>i</sub> − '
                 '(A<sup>p</sup>)<sub>ij</sub>) je najväčšie x, pre ktoré A<sup>p</sup> ⊗ x ≤ C.</p>')
    if not res.reachable:
        if math.isfinite(res.mu) and res.mu > 0:
            parts.append(f"<h2>Čebyševovo najlepšie riešenie (μ = {fmt(res.mu)})</h2>")
            parts.append(side_by_side(("x̄ + μ", vec(res.x_cheb)),
                                      (f"A<sup>{p}</sup> ⊗ (x̄ + μ)", vec(res.Ax_cheb)),
                                      ("C", vec(res.C))))
            parts.append(f'<p>Maximálna odchýlka max |A<sup>p</sup> ⊗ (x̄ + μ) − C| = '
                         f'<b>{fmt(res.mu)}</b>.</p>')
        else:
            parts.append(f'<p style="color:{BAD};">Niektorý riadok A<sup>p</sup> obsahuje iba ε – '
                         'tento čas nie je možné dosiahnuť ani priblížiť.</p>')
    return "".join(parts)


def steps_html(A: np.ndarray, p: int, res: Result) -> str:
    n = A.shape[0]
    idx = _idx(n)
    C = res.C.ravel()
    Ap = res.Ap
    x = res.x.ravel()
    out = [CSS, "<h2>Krok 1 – mocniny matice A</h2>",
           '<p class="muted">(X ⊗ Y)<sub>ij</sub> = max<sub>k</sub> (x<sub>ik</sub> + y<sub>kj</sub>)</p>']
    P = powers(A, p)
    ks = list(range(1, p + 1))
    if p > 8:
        ks = [1, 2, 3, None, p - 1, p]
    row = []
    for k in ks:
        if k is None:
            row.append(("…", '<p class="muted">…</p>'))
        else:
            row.append((f"A<sup>{k}</sup>", matrix_html(P[k - 1], idx, idx)))
        if len(row) == 3:
            out.append(side_by_side(*row))
            row = []
    if row:
        out.append(side_by_side(*row))

    # Krok 2
    out.append("<h2>Krok 2 – hlavné riešenie x̄</h2>")
    out.append('<p class="muted">x̄<sub>j</sub> = min<sub>i</sub> (C<sub>i</sub> − '
               '(A<sup>p</sup>)<sub>ij</sub>);  pre (A<sup>p</sup>)<sub>ij</sub> = ε je rozdiel +∞. '
               'Žlté bunky v A<sup>p</sup> sú tie, kde sa minimum dosiahlo.</p>')
    arg = argmin_principal(Ap, C)
    lines = []
    for j in range(n):
        terms = []
        for i in range(n):
            a = Ap[i, j]
            t = "+∞" if a == -math.inf else fmt(C[i] - a)
            if i in arg[j]:
                t = f"<b>{t}</b>"
            terms.append(t)
        lines.append(f"x̄<sub>{j + 1}</sub> = min({', '.join(terms)}) = <b>{fmt(x[j])}</b>")
    hl = {(i, j) for j in range(n) for i in arg[j]}
    out.append(side_by_side((f"A<sup>{p}</sup>", matrix_html(Ap, idx, idx, hl_cells=hl)),
                            ("Výpočet", '<p class="mono">' + "<br>".join(lines) + "</p>")))

    # Krok 3
    out.append(f"<h2>Krok 3 – kontrola A<sup>{p}</sup> ⊗ x̄ = C</h2>")
    lines = []
    for i in range(n):
        terms = []
        for j in range(n):
            a = Ap[i, j]
            terms.append("ε" if a == -math.inf or not math.isfinite(x[j]) else fmt(a + x[j]))
        ok = abs(res.Ax[i, 0] - C[i]) <= 1e-9
        mark = (f'<span style="color:{OK};">= {fmt(C[i])} ✔</span>' if ok else
                f'<span style="color:{BAD};">≠ {fmt(C[i])} ✘</span>')
        lines.append(f"(A<sup>p</sup> ⊗ x̄)<sub>{i + 1}</sub> = max({', '.join(terms)}) = "
                     f"<b>{fmt(res.Ax[i, 0])}</b> {mark}")
    out.append('<p class="mono">' + "<br>".join(lines) + "</p>")

    # Krok 4
    out.append("<h2>Krok 4 – záver</h2>")
    out.append(banner(res))
    if not res.reachable:
        d = C - res.Ax.ravel()
        ds = ", ".join(fmt(v) if math.isfinite(v) else "—" for v in d)
        out.append(f'<p>Odchýlky C<sub>i</sub> − (A<sup>p</sup> ⊗ x̄)<sub>i</sub> = ({ds})</p>')
        if math.isfinite(res.mu):
            out.append(f"<p>μ = max odchýlka / 2 = <b>{fmt(res.mu)}</b>, Čebyševovo riešenie "
                       f"x̄ + μ = ({', '.join(fmt(v) for v in res.x_cheb.ravel())}).</p>")

    # Krok 5
    out.append("<h2>Krok 5 – priebeh po etapách x(k) = A<sup>k</sup> ⊗ x̄</h2>")
    T = res.trajectory
    out.append(matrix_html(T, [f"stroj {i}" for i in idx],
                           [f"k={k}" for k in range(T.shape[1])]))
    return "".join(out)


def latex_report(A: np.ndarray, p: int, res: Result) -> str:
    L = [
        "% DDS – Projekt 4, vygenerované programom (vložiť do Beamer snímky)",
        "% potrebuje \\usepackage{amsmath}",
        "\\[",
        f"A = {to_latex(A)}, \\qquad A^{{{p}}} = {to_latex(res.Ap)}",
        "\\]",
        "\\[",
        f"C = {to_latex(res.C)}, \\quad \\bar{{x}} = {to_latex(res.x)}, \\quad "
        f"A^{{{p}}} \\otimes \\bar{{x}} = {to_latex(res.Ax)}",
        "\\]",
    ]
    if res.reachable:
        L.append("Časy $C$ \\textbf{sú dosiahnuteľné}: $A^{%d} \\otimes \\bar{x} = C$." % p)
    else:
        L.append("Časy $C$ \\textbf{nie sú dosiahnuteľné}: $A^{%d} \\otimes \\bar{x} \\neq C$." % p)
        if math.isfinite(res.mu) and res.mu > 0:
            L += ["", "Čebyševovo najlepšie riešenie ($\\mu = %s$):" % fmt(res.mu),
                  "\\[",
                  f"\\bar{{x}} + \\mu = {to_latex(res.x_cheb)}, \\quad "
                  f"A^{{{p}}} \\otimes (\\bar{{x}} + \\mu) = {to_latex(res.Ax_cheb)}",
                  "\\]"]
    return "\n".join(L) + "\n"
