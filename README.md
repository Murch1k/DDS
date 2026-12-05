# DDS – Projekt 4

Overenie dosiahnuteľnosti časov ukončenia p-etapového projektu pomocou
riešiteľnosti sústavy `A^p ⊗ x = C` v max-plus algebre.

- **MATLAB** (`matlab/`) robí výpočet: `solve_dds.m`.
- **Python** (`app/`) je GUI s grafmi; volá MATLAB cez MATLAB Engine API.

```
matlab/
  solve_dds.m       # algoritmus: A^p, hlavné riešenie, kontrola, Čebyšev
  run_example.m     # ukážka v konzole MATLABu
app/
  main.py           # okno aplikácie (PySide6)
  style.py          # vzhľad (farby, Qt Style Sheet)
  report.py         # HTML výsledky, postup krok za krokom, export do LaTeXu
  matlab_bridge.py  # spojenie Python ↔ MATLAB
  plots.py          # grafy (matplotlib, networkx)
  maxplus.py        # parsovanie vstupu, formátovanie, záložný solver v numpy
requirements.txt
```

## Установка (VS Code, Windows/macOS)

1. Создать виртуальное окружение и поставить зависимости:
   ```
   python -m venv .venv
   .venv\Scripts\activate          # Windows  (macOS: source .venv/bin/activate)
   pip install -r requirements.txt
   ```
2. Поставить MATLAB Engine **из папки своего MATLAB** — так версия гарантированно совпадёт:
   ```
   cd "C:\Program Files\MATLAB\R2024b\extern\engines\python"
   python -m pip install .
   ```
   (путь к MATLAB узнать командой `matlabroot` в самом MATLAB).
   Версия Python должна поддерживаться вашим релизом MATLAB — если `pip install`
   ругается, посмотрите таблицу совместимости на сайте MathWorks
   («Versions of Python Compatible with MATLAB Products»).
3. Запуск из корня репозитория:
   ```
   python app/main.py
   ```
   При старте MATLAB поднимается в фоне (10–30 с), кнопка «Riešiť» станет
   активной, внизу будет написано `Solver: MATLAB (solve_dds.m)`.

Если MATLAB Engine не установлен, приложение всё равно запустится и посчитает
тем же алгоритмом на numpy (внизу будет `Solver: Python (referenčný)`).
Принудительно без MATLAB: `python app/main.py --no-matlab`.

## Krátky manuál

1. Zadaj rozmer `n` a počet etáp `p`.
2. Vyplň maticu `A` (prázdna bunka, `e` alebo `ε` = ε = −∞) a vektor `C`,
   alebo vyber hotový príklad (**Načítať**) či **🎲 Náhodná matica**.
   Chybné bunky sa po stlačení Riešiť zafarbia na červeno (tooltip povie prečo).
3. Stlač **Riešiť** (alebo `Ctrl+Enter`).
4. Záložky:
   - **Výsledky** – záver (zelený / červený), `A`, `A^p`, `C`, `x̄`, `A^p ⊗ x̄`;
     riadky, kde sa čas nedosiahne, sú červené; prípadne Čebyševovo riešenie.
   - **Postup krok za krokom** – mocniny `A^k`, výpočet každého `x̄_j` (žlté bunky
     = kde sa dosiahlo minimum), kontrola každého riadku, záver, priebeh `x(k)`.
   - **Porovnanie časov** – požadované `C` vs. dosiahnuté časy (s hodnotami).
   - **Priebeh po etapách** – `x(k) = A^k ⊗ x̄` pre `k = 0..p`, hviezdička = `C`.
   - **Graf matice** – hrana `j → i` s váhou `a_ij`, `↻` = slučka `a_ii`;
     posuvníkom vyber etapu `k` a oranžovo sa zvýraznia kritické hrany
     (na ktorých sa dosahuje maximum v `x(k) = A ⊗ x(k−1)`).
5. Panel nástrojov / menu **Súbor**:
   - **Otvoriť / Uložiť vstup** (`Ctrl+O` / `Ctrl+S`) – JSON so `n`, `p`, `A`, `C`.
   - **Export grafov** (`Ctrl+E`) – všetky tri grafy ako PNG + PDF do zvoleného priečinka.
   - **Export LaTeX** (`Ctrl+L`) – matice a záver ako `.tex` (aj do schránky),
     priamo na vloženie do Beamer prezentácie (potrebuje `amsmath`).

## Algoritmus

1. `A^p = A ⊗ A ⊗ … ⊗ A` (p-krát), `(X ⊗ Y)_ij = max_k (x_ik + y_kj)`.
2. Hlavné riešenie `x̄_j = min_i (C_i − (A^p)_ij)` (najväčšie x s `A^p ⊗ x ≤ C`).
3. Časy `C` sú dosiahnuteľné ⇔ `A^p ⊗ x̄ = C`; potom `x̄` sú najneskoršie časy začatia.
4. Inak Čebyševovo najlepšie riešenie: `μ = max_i (C_i − (A^p ⊗ x̄)_i) / 2`,
   `x = x̄ + μ`, odchýlka `max |A^p ⊗ x − C| = μ`.
