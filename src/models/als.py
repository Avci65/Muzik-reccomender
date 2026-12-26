"""Sparse CSR Implicit ALS model and Hu et al. (2008) confidence matrix builder."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Literal

import implicit
import numpy as np
import scipy
import scipy.sparse as sp
from implicit.cpu.als import AlternatingLeastSquares

WeightingType = Literal["binary", "raw", "log"]
_VALID_WEIGHTINGS: tuple[str, ...] = ("binary", "raw", "log")


def _check_array_nonneg_finite(arr: np.ndarray, name: str, stage: str) -> None:
    if arr.size == 0:
        return
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} contains NaN or Inf values ({stage})")
    if np.any(arr < 0):
        raise ValueError(f"{name} contains negative play counts ({stage})")


def validate_nonneg_csr(play_counts_csr: sp.spmatrix, name: str = "play_counts_csr") -> sp.csr_matrix:
    """Return a clean float32 CSR copy after validating finite non-negative entries."""
    if not sp.issparse(play_counts_csr):
        raise TypeError(f"{name} must be a scipy sparse matrix, got {type(play_counts_csr).__name__}")
    if play_counts_csr.ndim != 2:
        raise ValueError(f"{name} must be 2D, got shape {play_counts_csr.shape}")

    # Validate raw entries BEFORE .tocsr()/.sum_duplicates() so cancelling duplicates (+2, -1)
    # in COO or other sparse formats cannot silently coalesce before rejection.
    fmt = getattr(play_counts_csr, "format", None)
    if fmt == "dok":
        raw_vals = np.fromiter(play_counts_csr.values(), dtype=np.float64)
        _check_array_nonneg_finite(raw_vals, name, "raw entries")
    elif fmt == "lil":
        for row_vals in play_counts_csr.data:
            if len(row_vals):
                _check_array_nonneg_finite(np.asarray(row_vals, dtype=np.float64), name, "raw entries")
    elif hasattr(play_counts_csr, "data"):
        _check_array_nonneg_finite(np.asarray(play_counts_csr.data), name, "raw entries")

    csr = play_counts_csr.tocsr(copy=True)
    _check_array_nonneg_finite(csr.data, name, "after CSR conversion")

    csr.sum_duplicates()
    _check_array_nonneg_finite(csr.data, name, "after summing duplicates")

    csr.eliminate_zeros()
    csr.sort_indices()
    if csr.dtype != np.float32:
        csr = csr.astype(np.float32)
        _check_array_nonneg_finite(csr.data, name, "after float32 cast")
    return csr


def get_peak_rss_mb() -> float | None:
    """Best-effort process peak resident set size in MiB without requiring psutil."""
    if sys.platform == "win32":
        try:
            class _ProcessMemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", ctypes.wintypes.DWORD),
                    ("PageFaultCount", ctypes.wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = ctypes.wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                ctypes.wintypes.HANDLE,
                ctypes.POINTER(_ProcessMemoryCounters),
                ctypes.wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = ctypes.wintypes.BOOL
            pmc = _ProcessMemoryCounters()
            pmc.cb = ctypes.sizeof(pmc)
            if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                return float(round(pmc.PeakWorkingSetSize / (1024.0 * 1024.0), 3))
        except Exception:
            pass
    else:
        try:
            import resource

            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            divisor = 1024.0 * 1024.0 if sys.platform == "darwin" else 1024.0
            return float(round(usage / divisor, 3))
        except Exception:
            pass

    try:
        import psutil  # type: ignore[import-not-found]

        mem_info = psutil.Process(os.getpid()).memory_info()
        peak_bytes = getattr(mem_info, "peak_wset", None) or mem_info.rss
        return float(round(peak_bytes / (1024.0 * 1024.0), 3))
    except Exception:
        return None


def _get_git_status() -> tuple[str | None, bool | None]:
    """Best-effort git commit hash and dirty flag for run manifests.

    The submission package is not a git repository; there the file ``COMMIT`` names the commit.
    """
    repo_root = Path(__file__).resolve().parents[2]
    packaged = repo_root / "COMMIT"
    if packaged.is_file():
        return packaged.read_text(encoding="utf-8").strip() or None, None
    try:
        commit_res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        commit = commit_res.stdout.strip() if commit_res.returncode == 0 else None
        status_res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        dirty = bool(status_res.stdout.strip()) if status_res.returncode == 0 else None
        return (commit or None), dirty
    except Exception:
        return None, None


def collect_runtime_metadata() -> dict[str, Any]:
    """Collect Python, library, hardware, and git metadata for run manifests."""
    git_commit, git_dirty = _get_git_status()
    return {
        "python_version": platform.python_version(),
        "package_versions": {
            "implicit": str(implicit.__version__),
            "numpy": str(np.__version__),
            "scipy": str(scipy.__version__),
        },
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor() or "unknown",
            "cpu_count": os.cpu_count(),
            "accelerator": "cpu",
        },
        "git_commit": git_commit,
        "git_dirty": git_dirty,
    }


def build_confidence_csr(
    play_counts_csr: sp.spmatrix,
    weighting: WeightingType,
    alpha: float,
) -> sp.csr_matrix:
    """Build Hu et al. (2008) sparse CSR confidence matrix ``c_ui = 1 + alpha * f(r_ui)``.

    Only positive observed interactions are stored in the returned float32 CSR matrix;
    unobserved pairs remain absent (implicitly ``c_ui = 1.0, p_ui = 0`` in ``implicit``).
    """
    if weighting not in _VALID_WEIGHTINGS:
        raise ValueError(f"weighting must be one of {_VALID_WEIGHTINGS}, got {weighting!r}")
    if isinstance(alpha, bool) or not np.isfinite(alpha) or alpha < 0.0:
        raise ValueError(f"alpha must be a finite non-negative float, got {alpha!r}")

    csr = validate_nonneg_csr(play_counts_csr, name="play_counts_csr")
    if csr.nnz == 0:
        return sp.csr_matrix(csr.shape, dtype=np.float32)

    r_vals = csr.data.astype(np.float64, copy=False)
    if weighting == "binary":
        f_vals = np.ones(csr.nnz, dtype=np.float64)
    elif weighting == "raw":
        f_vals = r_vals
    else:
        f_vals = np.log1p(r_vals)

    conf_data = (1.0 + float(alpha) * f_vals).astype(np.float32)
    if not np.all(np.isfinite(conf_data)):
        raise ValueError("Confidence matrix values overflowed float32 to non-finite (NaN or Inf)")
    out = sp.csr_matrix(
        (conf_data, csr.indices.copy(), csr.indptr.copy()),
        shape=csr.shape,
        dtype=np.float32,
    )
    out.sort_indices()
    return out


class ImplicitALSModel:
    """Sparse CPU Implicit ALS wrapper enforcing exact Hu et al. confidence semantics."""

    def __init__(
        self,
        factors: int = 64,
        regularization: float = 0.1,
        alpha: float = 10.0,
        weighting: WeightingType = "log",
        iterations: int = 15,
        seed: int = 42,
        num_threads: int = 0,
    ) -> None:
        if isinstance(factors, bool) or factors <= 0:
            raise ValueError(f"factors must be positive, got {factors!r}")
        if isinstance(regularization, bool) or not np.isfinite(regularization) or regularization < 0.0:
            raise ValueError(f"regularization must be finite and non-negative, got {regularization!r}")
        if isinstance(alpha, bool) or not np.isfinite(alpha) or alpha < 0.0:
            raise ValueError(f"alpha must be finite and non-negative, got {alpha!r}")
        if weighting not in _VALID_WEIGHTINGS:
            raise ValueError(f"weighting must be one of {_VALID_WEIGHTINGS}, got {weighting!r}")
        if isinstance(iterations, bool) or iterations <= 0:
            raise ValueError(f"iterations must be positive, got {iterations!r}")
        if isinstance(num_threads, bool) or num_threads < 0:
            raise ValueError(f"num_threads must be non-negative, got {num_threads!r}")

        self.factors = int(factors)
        self.regularization = float(regularization)
        self.alpha = float(alpha)
        self.weighting: WeightingType = weighting
        self.iterations = int(iterations)
        self.seed = int(seed)
        self.num_threads = int(num_threads)

        self.backend = "cpu"
        self.implicit_version = str(implicit.__version__)
        self.fit_seconds: float | None = None
        self.peak_rss_mb: float | None = None
        self.n_users: int | None = None
        self.n_items: int | None = None
        self.nnz: int | None = None
        self._is_fitted = False

        # alpha=1.0 is mandatory because build_confidence_csr already encodes 1.0 + alpha * f(r_ui).
        self._model = self._create_solver()

    def _create_solver(self) -> AlternatingLeastSquares:
        return AlternatingLeastSquares(
            factors=self.factors,
            regularization=self.regularization,
            alpha=1.0,
            iterations=self.iterations,
            random_state=self.seed,
            num_threads=self.num_threads,
        )

    @property
    def model(self) -> AlternatingLeastSquares:
        """Return the underlying implicit CPU AlternatingLeastSquares instance."""
        return self._model

    @property
    def user_factors(self) -> np.ndarray:
        """Return fitted user latent factor matrix (U x factors)."""
        if not self._is_fitted or self._model.user_factors is None:
            raise RuntimeError("ImplicitALSModel must be fitted before accessing user_factors")
        return self._model.user_factors

    @property
    def item_factors(self) -> np.ndarray:
        """Return fitted item latent factor matrix (I x factors)."""
        if not self._is_fitted or self._model.item_factors is None:
            raise RuntimeError("ImplicitALSModel must be fitted before accessing item_factors")
        return self._model.item_factors

    def fit(self, play_counts_csr: sp.spmatrix) -> ImplicitALSModel:
        """Fit CPU Implicit ALS on a sparse user-item play-count CSR matrix."""
        if not sp.issparse(play_counts_csr):
            raise TypeError(
                f"play_counts_csr must be a scipy sparse matrix, got {type(play_counts_csr).__name__}"
            )
        if play_counts_csr.ndim != 2 or play_counts_csr.shape[0] <= 0 or play_counts_csr.shape[1] <= 0:
            raise ValueError(
                f"play_counts_csr must have positive 2D shape, got {play_counts_csr.shape}"
            )

        c_csr = build_confidence_csr(
            play_counts_csr,
            weighting=self.weighting,
            alpha=self.alpha,
        )

        self._model = self._create_solver()
        t0 = time.perf_counter()
        self._model.fit(c_csr, show_progress=False)
        self.fit_seconds = float(time.perf_counter() - t0)
        self.peak_rss_mb = get_peak_rss_mb()
        self.n_users = int(c_csr.shape[0])
        self.n_items = int(c_csr.shape[1])
        self.nnz = int(c_csr.nnz)
        self._is_fitted = True
        return self

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        """Score all items for a batch of user indices without materializing U x I."""
        if not self._is_fitted:
            raise RuntimeError("ImplicitALSModel must be fitted before calling score_batch")
        assert self.n_users is not None and self.n_items is not None

        idx = np.asarray(user_indices, dtype=np.int64)
        if idx.ndim != 1:
            raise ValueError(f"user_indices must be 1D, got shape {idx.shape}")
        if idx.size == 0:
            return np.empty((0, self.n_items), dtype=np.float32)
        if idx.min() < 0 or idx.max() >= self.n_users:
            raise IndexError(
                f"user_indices out of bounds for n_users={self.n_users}: "
                f"min={int(idx.min())}, max={int(idx.max())}"
            )

        scores = self.user_factors[idx] @ self.item_factors.T
        return scores.astype(np.float32, copy=False)

    def get_metadata(self) -> dict[str, Any]:
        """Return JSON-serializable run-manifest metadata for this model instance."""
        runtime = collect_runtime_metadata()
        counts: dict[str, int] | None = None
        if self._is_fitted and self.n_users is not None and self.n_items is not None and self.nnz is not None:
            counts = {
                "fit_users": self.n_users,
                "fit_items": self.n_items,
                "fit_unique_pairs": self.nnz,
            }

        return {
            "model_name": f"als_{self.weighting}",
            "library": "implicit.cpu.als.AlternatingLeastSquares",
            "implicit_version": self.implicit_version,
            "backend": self.backend,
            "seed": self.seed,
            "hyperparams": {
                "factors": self.factors,
                "regularization": self.regularization,
                "alpha": self.alpha,
                "model_alpha": float(self._model.alpha),
                "weighting": self.weighting,
                "iterations": self.iterations,
                "num_threads": self.num_threads,
            },
            "fit_seconds": self.fit_seconds,
            "peak_rss_mb": self.peak_rss_mb,
            "counts": counts,
            **runtime,
        }
