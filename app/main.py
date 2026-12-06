"""DDS – Projekt 4: overenie dosiahnutelnosti casov ukoncenia p-etapoveho
projektu pomocou riesitelnosti sustavy A^p (x) x = C v max-plus algebre.

Spustenie:  python app/main.py          (s MATLABom)
            python app/main.py --no-matlab
"""
from __future__ import annotations

import json
import math
import random
import sys
import threading
from pathlib import Path

import numpy as np
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QAction, QColor, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QMainWindow, QMessageBox, QPushButton, QSlider,
    QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser,
    QToolBar, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

import plots
import report
from matlab_bridge import Solver
from maxplus import Result, fmt, mp_mult, parse_cell, powers
from style import CELL_ERR, QSS

E = "e"
# (nazov, A, C, p)
EXAMPLES = [
    ("1 · nedosiahnuteľné, 4×4",
     [[4, 5, 2, E], [E, 5, E, 10], [E, 3, 7, 6], [E, E, 8, 9]], [50, 50, 50, 50], 4),
    ("2 · dosiahnuteľné, 4×4",
     [[4, 5, 2, E], [E, 5, E, 10], [E, 3, 7, 6], [E, E, 8, 9]], [33, 37, 33, 36], 4),
    ("3 · malý 3×3, p = 2",
     [[3, E, 1], [2, 4, E], [E, 1, 2]], [10, 12, 9], 2),
    ("4 · väčší 5×5, p = 3",
     [[2, 6, E, E, 1], [E, 3, 4, E, E], [5, E, 1, 2, E], [E, E, 3, 4, 7], [1, E, E, 2, 3]],
     [30, 28, 31, 33, 29], 3),
]
CELL_H = 30
DEFAULT_DIR = Path(__file__).resolve().parent.parent


class EngineSignals(QObject):
    ready = Signal(bool, str)


class PlotTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.figure = Figure(figsize=(6, 4.5), dpi=100, facecolor="white")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(8, 8, 8, 8)
        self.lay.addWidget(self.canvas, 1)

        self.redraw_fn = None   # funkcia, ktora graf nakresli znova (pri zmene velkosti)

    def redraw(self) -> None:
        self.canvas.draw_idle()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.redraw_fn is not None:   # legenda sa prisposobi novej sirke
            self.redraw_fn()
            self.canvas.draw_idle()


def make_table(rows: int, cols: int) -> QTableWidget:
    t = QTableWidget(rows, cols)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
    t.verticalHeader().setDefaultSectionSize(CELL_H)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    return t


class MainWindow(QMainWindow):
    def __init__(self, use_matlab: bool = True) -> None:
        super().__init__()
        self.setWindowTitle("DDS – Projekt 4: dosiahnuteľnosť časov ukončenia")
        self.resize(1280, 780)
        self.solver = Solver()
        self.last: tuple[np.ndarray, int, Result] | None = None
        self._filling = False

        # ---------- lavy panel: vstup ----------
        self.n_spin = QSpinBox(minimum=1, maximum=10, value=4)
        self.p_spin = QSpinBox(minimum=1, maximum=50, value=4)
        self.n_spin.valueChanged.connect(self.resize_tables)

        self.table_A = make_table(4, 4)
        self.table_C = make_table(1, 4)
        for t in (self.table_A, self.table_C):
            t.itemChanged.connect(self.on_cell_changed)

        form = QFormLayout()
        form.addRow("Rozmer n:", self.n_spin)
        form.addRow("Počet etáp p:", self.p_spin)
        box_par = QGroupBox("Parametre")
        box_par.setLayout(form)

        hint = QLabel("Prázdna bunka, „e“ alebo „ε“ = ε (−∞).")
        hint.setObjectName("hint")
        hint.setWordWrap(True)

        box_A = QGroupBox("Matica A")
        la = QVBoxLayout(box_A)
        la.addWidget(self.table_A)
        la.addWidget(hint)
        box_C = QGroupBox("Požadované časy ukončenia C")
        QVBoxLayout(box_C).addWidget(self.table_C)

        self.example_combo = QComboBox()
        for name, *_ in EXAMPLES:
            self.example_combo.addItem(name)
        btn_example = QPushButton("Načítať")
        btn_example.clicked.connect(lambda: self.load_example(self.example_combo.currentIndex()))
        ex_row = QHBoxLayout()
        ex_row.addWidget(self.example_combo, 1)
        ex_row.addWidget(btn_example)

        btn_random = QPushButton("🎲 Náhodná matica")
        btn_random.clicked.connect(self.random_inputs)
        btn_clear = QPushButton("Vymazať")
        btn_clear.clicked.connect(self.clear_inputs)
        btns = QHBoxLayout()
        btns.addWidget(btn_random)
        btns.addWidget(btn_clear)

        box_ex = QGroupBox("Vstupné dáta")
        lex = QVBoxLayout(box_ex)
        lex.addLayout(ex_row)
        lex.addLayout(btns)

        self.btn_solve = QPushButton("Riešiť  ▶")
        self.btn_solve.setObjectName("primary")
        self.btn_solve.setShortcut(QKeySequence("Ctrl+Return"))
        self.btn_solve.setToolTip("Ctrl+Enter")
        self.btn_solve.clicked.connect(self.solve)

        left = QVBoxLayout()
        left.setSpacing(6)
        left.addWidget(box_par)
        left.addWidget(box_A)
        left.addWidget(box_C)
        left.addStretch(1)
        left.addWidget(box_ex)
        left.addWidget(self.btn_solve)
        left_w = QWidget()
        left_w.setLayout(left)
        left_w.setFixedWidth(400)

        # ---------- pravy panel: vysledky ----------
        self.view_result = QTextBrowser()
        self.view_steps = QTextBrowser()
        self.tab_cmp = PlotTab()
        self.tab_traj = PlotTab()
        self.tab_graph = PlotTab()

        self.k_slider = QSlider(Qt.Horizontal, minimum=0, maximum=1, value=0)
        self.k_slider.valueChanged.connect(self.redraw_graph)
        self.k_label = QLabel()
        row = QHBoxLayout()
        row.addWidget(QLabel("Kritické hrany v etape:"))
        row.addWidget(self.k_slider, 1)
        row.addWidget(self.k_label)
        self.tab_graph.lay.addLayout(row)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.view_result, "Výsledky")
        self.tabs.addTab(self.view_steps, "Postup krok za krokom")
        self.tabs.addTab(self.tab_cmp, "Porovnanie časov")
        self.tabs.addTab(self.tab_traj, "Priebeh po etapách")
        self.tabs.addTab(self.tab_graph, "Graf matice")

        central = QWidget(objectName="central")
        lay = QHBoxLayout(central)
        lay.setContentsMargins(10, 4, 10, 10)
        lay.setSpacing(12)
        lay.addWidget(left_w)
        lay.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

        self._build_actions()
        self.solver_label = QLabel()
        self.statusBar().addPermanentWidget(self.solver_label)

        self.load_example(0)
        self.view_result.setHtml(report.CSS + '<p class="muted" style="font-size:12pt;">'
                                 "Zadaj vstup a stlač <b>Riešiť</b>.</p>")

        # ---------- MATLAB Engine sa spusta na pozadi ----------
        self.engine_signals = EngineSignals()
        self.engine_signals.ready.connect(self.on_engine_ready)
        if use_matlab:
            self.btn_solve.setEnabled(False)
            self.btn_solve.setText("Spúšťam MATLAB…")
            self.solver_label.setText("Solver: spúšťam MATLAB Engine…")
            threading.Thread(target=self._start_engine, daemon=True).start()
        else:
            self.on_engine_ready(False, "MATLAB vypnutý parametrom --no-matlab.")

    # ------------------------------------------------------------------
    def _build_actions(self) -> None:
        tb = QToolBar("Nástroje")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addToolBar(tb)
        menu = self.menuBar().addMenu("Súbor")

        def act(text, slot, shortcut=None):
            a = QAction(text, self)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            menu.addAction(a)
            tb.addAction(a)
            return a

        act("📂 Otvoriť…", self.open_json, "Ctrl+O")
        act("💾 Uložiť vstup…", self.save_json, "Ctrl+S")
        menu.addSeparator()
        tb.addSeparator()
        act("🖼 Export grafov…", self.export_plots, "Ctrl+E")
        act("∑ Export LaTeX…", self.export_latex, "Ctrl+L")
        menu.addSeparator()
        quit_a = QAction("Koniec", self)
        quit_a.setShortcut(QKeySequence("Ctrl+Q"))
        quit_a.triggered.connect(self.close)
        menu.addAction(quit_a)

        help_menu = self.menuBar().addMenu("Pomoc")
        about = QAction("O programe", self)
        about.triggered.connect(self.about)
        help_menu.addAction(about)

    def _start_engine(self) -> None:
        ok = self.solver.start()
        self.engine_signals.ready.emit(ok, self.solver.error or "")

    def on_engine_ready(self, ok: bool, err: str) -> None:
        self.btn_solve.setEnabled(True)
        self.btn_solve.setText("Riešiť  ▶")
        if ok:
            self.solver_label.setText("🟢 Solver: MATLAB (solve_dds.m)")
        else:
            self.solver_label.setText("🟡 Solver: Python (referenčný)")
            self.solver_label.setToolTip(err)
            self.statusBar().showMessage(err, 8000)

    # ---------------------------- vstup -------------------------------
    def resize_tables(self, n: int) -> None:
        self._filling = True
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
        self._filling = False
        self.fit_tables()

    def fit_tables(self) -> None:
        """Vyska tabuliek presne podla poctu riadkov (bez posuvnika do n = 5)."""
        n = self.table_A.rowCount()
        for t, rows in ((self.table_A, min(n, 5)), (self.table_C, 1)):
            hh = t.horizontalHeader()
            hdr = max(hh.height(), hh.sizeHint().height())
            h = hdr + CELL_H * rows + 2 * t.frameWidth() + 8
            t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded if t.rowCount() > rows
                                         else Qt.ScrollBarAlwaysOff)
            t.setFixedHeight(h)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.fit_tables()

    def _set(self, t: QTableWidget, r: int, c: int, v) -> None:
        item = QTableWidgetItem("" if v is None else str(v))
        item.setTextAlignment(Qt.AlignCenter)
        t.setItem(r, c, item)

    def fill(self, A, C, p: int) -> None:
        n = len(A)
        self.n_spin.setValue(n)
        self.resize_tables(n)
        self.p_spin.setValue(p)
        self._filling = True
        for i in range(n):
            for j in range(n):
                self._set(self.table_A, i, j, A[i][j])
            self._set(self.table_C, 0, i, C[i])
        self._filling = False

    def load_example(self, idx: int) -> None:
        name, A, C, p = EXAMPLES[idx]
        self.fill(A, C, p)
        self.statusBar().showMessage(f"Načítaný príklad {name}", 4000)

    def clear_inputs(self) -> None:
        self._filling = True
        for t in (self.table_A, self.table_C):
            for r in range(t.rowCount()):
                for c in range(t.columnCount()):
                    self._set(t, r, c, "")
        self._filling = False

    def random_inputs(self) -> None:
        n, p = self.n_spin.value(), self.p_spin.value()
        A = np.full((n, n), -math.inf)
        for i in range(n):
            for j in range(n):
                if i == j or random.random() < 0.65:
                    A[i, j] = random.randint(0, 9)
        reachable = random.random() < 0.5
        x0 = np.array([[random.randint(0, 10)] for _ in range(n)], dtype=float)
        C = mp_mult(powers(A, p)[-1], x0).ravel()
        if not reachable:
            i = random.randrange(n)
            C[i] += random.randint(1, 5)
        cells = [[fmt(v) if math.isfinite(v) else E for v in row] for row in A]
        self.fill(cells, [fmt(v) for v in C], p)
        self.statusBar().showMessage(
            "Náhodný vstup vygenerovaný – " + ("C sú zostrojené ako dosiahnuteľné."
                                               if reachable else "C sú zámerne posunuté."), 5000)

    def on_cell_changed(self, item: QTableWidgetItem) -> None:
        if self._filling:
            return
        item.setBackground(QColor(0, 0, 0, 0))
        item.setToolTip("")

    def _mark(self, t: QTableWidget, r: int, c: int, msg: str) -> None:
        item = t.item(r, c)
        self._filling = True
        item.setBackground(QColor(CELL_ERR))
        item.setToolTip(msg)
        self._filling = False

    def read_inputs(self) -> tuple[np.ndarray, np.ndarray, int]:
        n = self.n_spin.value()
        A = np.full((n, n), -math.inf)
        C = np.zeros(n)
        errors: list[str] = []
        for i in range(n):
            for j in range(n):
                txt = self.table_A.item(i, j).text()
                try:
                    A[i, j] = parse_cell(txt)
                    if A[i, j] == math.inf or math.isnan(A[i, j]):
                        raise ValueError
                except ValueError:
                    msg = f"A[{i + 1},{j + 1}]: neplatná hodnota „{txt}“"
                    errors.append(msg)
                    self._mark(self.table_A, i, j, msg)
            txt = self.table_C.item(0, i).text()
            try:
                C[i] = parse_cell(txt)
                if not math.isfinite(C[i]):
                    raise ValueError
            except ValueError:
                msg = f"C[{i + 1}]: musí byť konečné číslo (je „{txt}“)"
                errors.append(msg)
                self._mark(self.table_C, 0, i, msg)
        if errors:
            raise ValueError("\n".join(errors))
        return A, C, self.p_spin.value()

    # ---------------------------- vypocet -----------------------------
    def solve(self) -> None:
        try:
            A, C, p = self.read_inputs()
        except ValueError as exc:
            self.statusBar().showMessage("Chybný vstup – opravte červené bunky.", 6000)
            QMessageBox.warning(self, "Chybný vstup", str(exc))
            return
        try:
            res = self.solver.solve(A, C, p)
        except Exception as exc:
            QMessageBox.critical(self, "Chyba výpočtu", str(exc))
            return
        self.show_result(A, p, res)

    def show_result(self, A: np.ndarray, p: int, res: Result) -> None:
        self.last = (A, p, res)
        self.view_result.setHtml(report.results_html(A, p, res))
        self.view_steps.setHtml(report.steps_html(A, p, res))

        self.tab_cmp.redraw_fn = lambda: plots.draw_comparison(self.tab_cmp.figure, res)
        self.tab_traj.redraw_fn = lambda: plots.draw_trajectory(self.tab_traj.figure, res)
        for tab in (self.tab_cmp, self.tab_traj):
            tab.redraw_fn()
            tab.redraw()
        self.k_slider.blockSignals(True)
        self.k_slider.setMaximum(p)
        self.k_slider.setValue(min(max(self.k_slider.value(), 0), p))
        self.k_slider.blockSignals(False)
        self.redraw_graph()
        self.statusBar().showMessage(
            "Hotovo – " + ("C sú dosiahnuteľné." if res.reachable else "C nie sú dosiahnuteľné."))

    def redraw_graph(self) -> None:
        k = self.k_slider.value()
        self.k_label.setText(f"k = {k}" if k else "vypnuté")
        if self.last is None:
            return
        A, _, res = self.last
        plots.draw_graph(self.tab_graph.figure, A, res, k or None)
        self.tab_graph.redraw()

    # ---------------------------- subory ------------------------------
    def save_json(self) -> None:
        n = self.n_spin.value()
        data = {
            "n": n, "p": self.p_spin.value(),
            "A": [[self.table_A.item(i, j).text().strip() or E for j in range(n)]
                  for i in range(n)],
            "C": [self.table_C.item(0, i).text().strip() for i in range(n)],
        }
        path, _ = QFileDialog.getSaveFileName(self, "Uložiť vstup", str(DEFAULT_DIR / "vstup.json"),
                                              "JSON (*.json)")
        if path:
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.statusBar().showMessage(f"Uložené: {path}", 5000)

    def open_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Otvoriť vstup", str(DEFAULT_DIR),
                                              "JSON (*.json)")
        if not path:
            return
        try:
            d = json.loads(Path(path).read_text(encoding="utf-8"))
            A, C, p = d["A"], d["C"], int(d["p"])
            n = len(A)
            if not (1 <= n <= 10) or any(len(r) != n for r in A) or len(C) != n:
                raise ValueError("A musí byť štvorcová (n ≤ 10) a C musí mať n prvkov.")
        except Exception as exc:
            QMessageBox.warning(self, "Chybný súbor", f"Súbor sa nepodarilo načítať:\n{exc}")
            return
        self.fill(A, C, p)
        self.statusBar().showMessage(f"Načítané: {path}", 5000)

    def _need_result(self) -> bool:
        if self.last is None:
            QMessageBox.information(self, "Najprv riešiť", "Najprv stlač „Riešiť“.")
            return False
        return True

    def export_plots(self) -> None:
        if not self._need_result():
            return
        folder = QFileDialog.getExistingDirectory(self, "Priečinok pre grafy", str(DEFAULT_DIR))
        if not folder:
            return
        names = {"porovnanie_casov": self.tab_cmp, "priebeh_po_etapach": self.tab_traj,
                 "graf_matice": self.tab_graph}
        for name, tab in names.items():
            for ext in ("png", "pdf"):
                tab.figure.savefig(Path(folder) / f"{name}.{ext}", dpi=200,
                                   bbox_inches="tight", facecolor="white")
        self.statusBar().showMessage(f"Grafy uložené do {folder} (PNG + PDF).", 6000)

    def export_latex(self) -> None:
        if not self._need_result():
            return
        A, p, res = self.last
        tex = report.latex_report(A, p, res)
        QApplication.clipboard().setText(tex)
        path, _ = QFileDialog.getSaveFileName(self, "Export LaTeX", str(DEFAULT_DIR / "vysledok.tex"),
                                              "LaTeX (*.tex)")
        if path:
            Path(path).write_text(tex, encoding="utf-8")
            self.statusBar().showMessage(f"LaTeX uložený do {path} a skopírovaný do schránky.", 6000)
        else:
            self.statusBar().showMessage("LaTeX skopírovaný do schránky.", 5000)

    def about(self) -> None:
        QMessageBox.about(
            self, "O programe",
            "<b>DDS – Projekt 4</b><br>Overenie dosiahnuteľnosti časov ukončenia "
            "p-etapového projektu riešením sústavy A<sup>p</sup> ⊗ x = C "
            "v max-plus algebre.<br><br>Výpočet: MATLAB (solve_dds.m), GUI: Python + PySide6."
            "<br><br>Skratky: Ctrl+Enter riešiť, Ctrl+O/Ctrl+S otvoriť/uložiť, "
            "Ctrl+E export grafov, Ctrl+L export LaTeX.")

    def closeEvent(self, event) -> None:
        self.solver.stop()
        super().closeEvent(event)


def main() -> None:
    app = QApplication(sys.argv)
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    win = MainWindow(use_matlab="--no-matlab" not in sys.argv)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
