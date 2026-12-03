"""DDS – Projekt 4: overenie dosiahnutelnosti casov ukoncenia p-etapoveho
projektu pomocou riesitelnosti sustavy A^p (x) x = C v max-plus algebre.

Spustenie:  python app/main.py
"""
from __future__ import annotations

import math
import sys
import threading

import numpy as np
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget, QFormLayout,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

import plots
from matlab_bridge import Solver
from maxplus import Result, fmt, fmt_matrix, parse_cell

EXAMPLE_A = [[4, 5, 2, "e"],
             ["e", 5, "e", 10],
             ["e", 3, 7, 6],
             ["e", "e", 8, 9]]
EXAMPLE_C = [50, 50, 50, 50]
EXAMPLE_P = 4


class EngineSignals(QObject):
    ready = Signal(bool, str)


class PlotTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.figure = Figure(figsize=(6, 4.5), facecolor="white")
        self.canvas = FigureCanvasQTAgg(self.figure)
        lay = QVBoxLayout(self)
        lay.addWidget(self.canvas)

    def redraw(self) -> None:
        self.canvas.draw_idle()


class MainWindow(QMainWindow):
    def __init__(self, use_matlab: bool = True) -> None:
        super().__init__()
        self.setWindowTitle("DDS – Projekt 4: dosiahnuteľnosť časov ukončenia")
        self.resize(1200, 720)
        self.solver = Solver()

        # ---------- lavy panel: vstup ----------
        self.n_spin = QSpinBox(minimum=1, maximum=10, value=4)
        self.p_spin = QSpinBox(minimum=1, maximum=50, value=EXAMPLE_P)
        self.n_spin.valueChanged.connect(self.resize_tables)

        self.table_A = QTableWidget()
        self.table_C = QTableWidget()
        for t in (self.table_A, self.table_C):
            t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            t.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)

        form = QFormLayout()
        form.addRow("Rozmer n:", self.n_spin)
        form.addRow("Počet etáp p:", self.p_spin)

        hint = QLabel("Prázdna bunka, „e“ alebo „ε“ = ε (−∞).")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #666666;")

        btn_example = QPushButton("Načítať príklad")
        btn_example.clicked.connect(self.load_example)
        btn_clear = QPushButton("Vymazať")
        btn_clear.clicked.connect(self.clear_inputs)
        self.btn_solve = QPushButton("Riešiť")
        self.btn_solve.setStyleSheet("font-weight: bold; padding: 6px;")
        self.btn_solve.clicked.connect(self.solve)

        btns = QHBoxLayout()
        btns.addWidget(btn_example)
        btns.addWidget(btn_clear)

        box_A = QGroupBox("Matica A")
        QVBoxLayout(box_A).addWidget(self.table_A)
        box_C = QGroupBox("Požadované časy ukončenia C")
        QVBoxLayout(box_C).addWidget(self.table_C)

        left = QVBoxLayout()
        left.addLayout(form)
        left.addWidget(box_A, 3)
        left.addWidget(box_C, 1)
        left.addWidget(hint)
        left.addLayout(btns)
        left.addWidget(self.btn_solve)
        left_w = QWidget()
        left_w.setLayout(left)
        left_w.setMaximumWidth(420)

        # ---------- pravy panel: vysledky ----------
        self.text = QPlainTextEdit(readOnly=True)
        self.text.setFont(QFont("Consolas, Menlo, monospace", 11))
        self.tab_graph = PlotTab()
        self.tab_cmp = PlotTab()
        self.tab_traj = PlotTab()
        self.tabs = QTabWidget()
        self.tabs.addTab(self.text, "Výsledky")
        self.tabs.addTab(self.tab_cmp, "Porovnanie časov")
        self.tabs.addTab(self.tab_traj, "Priebeh po etapách")
        self.tabs.addTab(self.tab_graph, "Graf matice")

        central = QWidget()
        lay = QHBoxLayout(central)
        lay.addWidget(left_w)
        lay.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

        self.resize_tables(4)
        self.load_example()

        # ---------- MATLAB Engine sa spusta na pozadi ----------
        self.engine_signals = EngineSignals()
        self.engine_signals.ready.connect(self.on_engine_ready)
        if use_matlab:
            self.btn_solve.setEnabled(False)
            self.statusBar().showMessage("Spúšťam MATLAB Engine…")
            threading.Thread(target=self._start_engine, daemon=True).start()
        else:
            self.on_engine_ready(False, "MATLAB vypnutý parametrom --no-matlab.")

    # ------------------------------------------------------------------
    def _start_engine(self) -> None:
        ok = self.solver.start()
        self.engine_signals.ready.emit(ok, self.solver.error or "")

    def on_engine_ready(self, ok: bool, err: str) -> None:
        self.btn_solve.setEnabled(True)
        if ok:
            self.statusBar().showMessage("Solver: MATLAB (solve_dds.m)")
        else:
            self.statusBar().showMessage(
                f"Solver: Python (referenčný) – {err}")

    # ------------------------------------------------------------------
    def resize_tables(self, n: int) -> None:
        self.table_A.setRowCount(n)
        self.table_A.setColumnCount(n)
        self.table_C.setRowCount(1)
        self.table_C.setColumnCount(n)
        labels = [str(i + 1) for i in range(n)]
        self.table_A.setHorizontalHeaderLabels(labels)
        self.table_A.setVerticalHeaderLabels(labels)
        self.table_C.setHorizontalHeaderLabels(labels)
        self.table_C.setVerticalHeaderLabels(["C"])
        for t in (self.table_A, self.table_C):
            for r in range(t.rowCount()):
                for c in range(t.columnCount()):
                    if t.item(r, c) is None:
                        item = QTableWidgetItem("")
                        item.setTextAlignment(Qt.AlignCenter)
                        t.setItem(r, c, item)

    def _set(self, t: QTableWidget, r: int, c: int, v) -> None:
        item = QTableWidgetItem(str(v))
        item.setTextAlignment(Qt.AlignCenter)
        t.setItem(r, c, item)

    def load_example(self) -> None:
        n = len(EXAMPLE_A)
        self.n_spin.setValue(n)
        self.resize_tables(n)
        self.p_spin.setValue(EXAMPLE_P)
        for i in range(n):
            for j in range(n):
                self._set(self.table_A, i, j, EXAMPLE_A[i][j])
            self._set(self.table_C, 0, i, EXAMPLE_C[i])

    def clear_inputs(self) -> None:
        n = self.n_spin.value()
        for t in (self.table_A, self.table_C):
            for r in range(t.rowCount()):
                for c in range(n):
                    self._set(t, r, c, "")

    def read_inputs(self) -> tuple[np.ndarray, np.ndarray, int]:
        n = self.n_spin.value()
        A = np.full((n, n), -math.inf)
        C = np.zeros(n)
        for i in range(n):
            for j in range(n):
                txt = self.table_A.item(i, j).text()
                try:
                    A[i, j] = parse_cell(txt)
                except ValueError:
                    raise ValueError(f"Neplatná hodnota v A[{i + 1},{j + 1}]: „{txt}“")
                if A[i, j] == math.inf:
                    raise ValueError(f"A[{i + 1},{j + 1}] nesmie byť +∞.")
            txt = self.table_C.item(0, i).text()
            try:
                C[i] = parse_cell(txt)
            except ValueError:
                raise ValueError(f"Neplatná hodnota v C[{i + 1}]: „{txt}“")
            if not math.isfinite(C[i]):
                raise ValueError(f"C[{i + 1}] musí byť konečné číslo.")
        return A, C, self.p_spin.value()

    # ------------------------------------------------------------------
    def solve(self) -> None:
        try:
            A, C, p = self.read_inputs()
        except ValueError as exc:
            QMessageBox.warning(self, "Chybný vstup", str(exc))
            return
        try:
            res = self.solver.solve(A, C, p)
        except Exception as exc:
            QMessageBox.critical(self, "Chyba výpočtu", str(exc))
            return
        self.show_result(A, p, res)

    def show_result(self, A: np.ndarray, p: int, res: Result) -> None:
        lines = [
            f"Solver: {res.source}",
            "",
            "Matica A:", fmt_matrix(A), "",
            f"A^{p}:", fmt_matrix(res.Ap), "",
            "Požadované časy C:", fmt_matrix(res.C.T), "",
            "Hlavné riešenie x̄  (x̄ⱼ = minᵢ (Cᵢ − (A^p)ᵢⱼ)):",
            fmt_matrix(res.x.T), "",
            f"A^{p} ⊗ x̄:", fmt_matrix(res.Ax.T), "",
        ]
        if res.reachable:
            lines += ["ZÁVER: Časy C SÚ dosiahnuteľné.",
                      "x̄ sú najneskoršie možné časy začatia."]
        else:
            lines += ["ZÁVER: Časy C NIE SÚ dosiahnuteľné (A^p ⊗ x̄ ≠ C)."]
            if math.isfinite(res.mu) and res.mu > 0:
                lines += [
                    "",
                    f"Čebyševovo najlepšie riešenie: μ = {fmt(res.mu)}",
                    "x̄ + μ:", fmt_matrix(res.x_cheb.T), "",
                    f"A^{p} ⊗ (x̄ + μ):", fmt_matrix(res.Ax_cheb.T),
                    f"max |A^p ⊗ (x̄ + μ) − C| = {fmt(res.mu)}",
                ]
            else:
                lines += ["Niektorý riadok A^p obsahuje iba ε – "
                          "tento čas nie je možné dosiahnuť ani priblížiť."]
        self.text.setPlainText("\n".join(lines))

        plots.draw_comparison(self.tab_cmp.figure, res)
        self.tab_cmp.redraw()
        plots.draw_trajectory(self.tab_traj.figure, res)
        self.tab_traj.redraw()
        plots.draw_graph(self.tab_graph.figure, A)
        self.tab_graph.redraw()
        self.statusBar().showMessage(
            f"Hotovo – solver: {res.source}. "
            + ("C sú dosiahnuteľné." if res.reachable else "C nie sú dosiahnuteľné."))

    def closeEvent(self, event) -> None:
        self.solver.stop()
        super().closeEvent(event)


def main() -> None:
    app = QApplication(sys.argv)
    win = MainWindow(use_matlab="--no-matlab" not in sys.argv)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
