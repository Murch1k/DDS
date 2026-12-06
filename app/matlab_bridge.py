"""Most medzi Pythonom a MATLABom cez MATLAB Engine API for Python.

Vypocet robi MATLAB (matlab/project_dds.m). Ak MATLAB Engine nie je
nainstalovany, aplikacia pouzije referencnu implementaciu v numpy, aby sa
dalo GUI testovat aj bez MATLABu (v okne sa zobrazi, ktory solver bezal).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from maxplus import Result, solve_reference

MATLAB_DIR = Path(__file__).resolve().parent.parent / "matlab"


def _to_np(v) -> np.ndarray:
    size = getattr(v, "size", None)
    arr = np.array(v, dtype=float)
    if isinstance(size, tuple):
        arr = arr.reshape(size)
    return np.atleast_2d(arr) if arr.ndim < 2 else arr


class Solver:
    def __init__(self) -> None:
        self.eng = None
        self.error: str | None = None

    def start(self) -> bool:
        """Spusti MATLAB Engine (trva niekolko sekund). Vrati True pri uspechu."""
        try:
            import matlab.engine  # noqa: F401  (balik 'matlabengine')
        except ImportError as exc:
            self.error = f"Balik matlabengine nie je nainstalovany ({exc})."
            return False
        try:
            self.eng = matlab.engine.start_matlab()
            self.eng.addpath(str(MATLAB_DIR), nargout=0)
            return True
        except Exception as exc:  # pragma: no cover - zavisi od instalacie MATLABu
            self.error = f"MATLAB sa nepodarilo spustit: {exc}"
            self.eng = None
            return False

    @property
    def uses_matlab(self) -> bool:
        return self.eng is not None

    def solve(self, A: np.ndarray, C: np.ndarray, p: int) -> Result:
        if self.eng is None:
            return solve_reference(A, C, p)

        import matlab

        mA = matlab.double(np.asarray(A, dtype=float).tolist())
        mC = matlab.double(np.asarray(C, dtype=float).reshape(-1, 1).tolist())
        R = self.eng.project_dds(mA, mC, float(p), nargout=1)

        return Result(
            Ap=_to_np(R["Ap"]),
            x=_to_np(R["x"]).reshape(-1, 1),
            Ax=_to_np(R["Ax"]).reshape(-1, 1),
            C=_to_np(R["C"]).reshape(-1, 1),
            reachable=bool(R["reachable"]),
            mu=float(R["mu"]),
            x_cheb=_to_np(R["x_cheb"]).reshape(-1, 1),
            Ax_cheb=_to_np(R["Ax_cheb"]).reshape(-1, 1),
            trajectory=_to_np(R["trajectory"]),
            trajectory_cheb=_to_np(R["trajectory_cheb"]),
            source="MATLAB",
        )

    def stop(self) -> None:
        if self.eng is not None:
            try:
                self.eng.quit()
            except Exception:
                pass
            self.eng = None
