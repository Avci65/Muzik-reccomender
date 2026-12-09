"""Sparse baseline recommenders (Random, Popularity, PersonalFrequency, SparseItemKNN)."""

from __future__ import annotations

import time
from typing import Any, Literal

import numpy as np
import scipy.sparse as sp

from src.models.als import collect_runtime_metadata, get_peak_rss_mb, validate_nonneg_csr

KNNWeightingType = Literal["binary", "log1p"]
KNNSimilarityType = Literal["cosine", "bm25"]
_VALID_KNN_WEIGHTINGS: tuple[str, ...] = ("binary", "log1p")
_VALID_KNN_SIMILARITIES: tuple[str, ...] = ("cosine", "bm25")


def _validate_user_indices(user_indices: np.ndarray, n_users: int | None = None) -> np.ndarray:
    """Validate a 1D batch of integer user indices."""
    users = np.asarray(user_indices, dtype=np.int64)
    if users.ndim != 1:
        raise ValueError(f"user_indices must be 1D, got shape {users.shape}")
    if users.size > 0:
        if users.min() < 0:
            raise IndexError(f"user_indices contains negative index {int(users.min())}")
        if n_users is not None and users.max() >= n_users:
            raise IndexError(
                f"user_indices out of bounds for n_users={n_users}: max={int(users.max())}"
            )
    return users


def _select_topk_offdiag_neighbors(
    nbrs: np.ndarray,
    vals: np.ndarray,
    target_item: int,
    k: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Select top-k positive off-diagonal neighbors by (-similarity, neighbor_idx)."""
    mask = (nbrs != target_item) & (vals > 0.0)
    if not np.any(mask):
        return np.empty(0, dtype=np.int32), np.empty(0, dtype=np.float32)

    cand_nbrs = nbrs[mask]
    cand_vals = vals[mask]
    n_cand = len(cand_nbrs)

    if n_cand <= k:
        order = np.lexsort((cand_nbrs, -cand_vals))
        return (
            cand_nbrs[order].astype(np.int32, copy=False),
            cand_vals[order].astype(np.float32, copy=False),
        )

    nth = n_cand - k
    kth_val = float(np.partition(cand_vals, nth)[nth])

    above_idx = np.flatnonzero(cand_vals > kth_val)
    rem = k - len(above_idx)
    if rem == 0:
        return (
            cand_nbrs[above_idx].astype(np.int32, copy=False),
            cand_vals[above_idx].astype(np.float32, copy=False),
        )

    tie_idx = np.flatnonzero(cand_vals == kth_val)
    if len(tie_idx) > rem:
        tie_part = np.argpartition(cand_nbrs[tie_idx], rem - 1)[:rem]
        tie_chosen = tie_idx[tie_part]
    else:
        tie_chosen = tie_idx

    chosen = np.concatenate([above_idx, tie_chosen])
    return (
        cand_nbrs[chosen].astype(np.int32, copy=False),
        cand_vals[chosen].astype(np.float32, copy=False),
    )


class RandomBaseline:
    """Deterministic per-user random scorer using np.random.default_rng([seed, u])."""

    def __init__(self, n_items: int, seed: int = 42) -> None:
        if isinstance(n_items, bool) or n_items <= 0:
            raise ValueError(f"n_items must be positive, got {n_items!r}")
        if isinstance(seed, bool):
            raise ValueError(f"seed must be an integer, got {seed!r}")
        self.n_items = int(n_items)
        self.seed = int(seed)
        self.n_users: int | None = None
        self.fit_seconds: float = 0.0
        self.peak_rss_mb: float | None = None

    def fit(self, play_counts_csr: sp.spmatrix | None = None) -> RandomBaseline:
        """Optionally validate training matrix dimensions and record metadata."""
        t0 = time.perf_counter()
        if play_counts_csr is not None:
            csr = validate_nonneg_csr(play_counts_csr, name="play_counts_csr")
            if csr.shape[0] <= 0 or csr.shape[1] != self.n_items:
                raise ValueError(
                    f"play_counts_csr shape {csr.shape} incompatible with n_items={self.n_items}"
                )
            self.n_users = int(csr.shape[0])
        self.fit_seconds = float(time.perf_counter() - t0)
        self.peak_rss_mb = get_peak_rss_mb()
        return self

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        """Generate deterministic float32 random scores for a user batch."""
        users = _validate_user_indices(user_indices, n_users=self.n_users)
        out = np.empty((len(users), self.n_items), dtype=np.float32)
        for row_idx, u_np in enumerate(users):
            rng = np.random.default_rng([self.seed, int(u_np)])
            out[row_idx] = rng.random(self.n_items, dtype=np.float32)
        return out

    def get_metadata(self) -> dict[str, Any]:
        """Return JSON-serializable run-manifest metadata."""
        counts: dict[str, int] | None = None
        if self.n_users is not None:
            counts = {"fit_users": self.n_users, "fit_items": self.n_items}
        return {
            "model_name": "random",
            "backend": "cpu",
            "seed": self.seed,
            "hyperparams": {"n_items": self.n_items},
            "fit_seconds": self.fit_seconds,
            "peak_rss_mb": self.peak_rss_mb,
            "counts": counts,
            **collect_runtime_metadata(),
        }


class PopularityBaseline:
    """Global fit-period play-count popularity baseline."""

    def __init__(self) -> None:
        self._global_counts: np.ndarray | None = None
        self.n_users: int | None = None
        self.n_items: int | None = None
        self.nnz: int | None = None
        self.fit_seconds: float | None = None
        self.peak_rss_mb: float | None = None

    def fit(self, play_counts_csr: sp.spmatrix) -> PopularityBaseline:
        """Aggregate total fit play counts per item from sparse CSR."""
        t0 = time.perf_counter()
        csr = validate_nonneg_csr(play_counts_csr, name="play_counts_csr")
        if csr.shape[0] <= 0 or csr.shape[1] <= 0:
            raise ValueError(f"play_counts_csr must have positive shape, got {csr.shape}")

        self._global_counts = np.asarray(csr.sum(axis=0)).ravel().astype(np.float32)
        self.n_users = int(csr.shape[0])
        self.n_items = int(csr.shape[1])
        self.nnz = int(csr.nnz)
        self.fit_seconds = float(time.perf_counter() - t0)
        self.peak_rss_mb = get_peak_rss_mb()
        return self

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        """Broadcast global play counts across the requested user batch."""
        if self._global_counts is None or self.n_users is None or self.n_items is None:
            raise RuntimeError("PopularityBaseline must be fitted before calling score_batch")
        users = _validate_user_indices(user_indices, n_users=self.n_users)
        return np.broadcast_to(self._global_counts, (len(users), self.n_items)).copy()

    def get_metadata(self) -> dict[str, Any]:
        """Return JSON-serializable run-manifest metadata."""
        counts: dict[str, int] | None = None
        if self.n_users is not None and self.n_items is not None and self.nnz is not None:
            counts = {
                "fit_users": self.n_users,
                "fit_items": self.n_items,
                "fit_unique_pairs": self.nnz,
            }
        return {
            "model_name": "popularity",
            "backend": "cpu",
            "hyperparams": {},
            "fit_seconds": self.fit_seconds,
            "peak_rss_mb": self.peak_rss_mb,
            "counts": counts,
            **collect_runtime_metadata(),
        }


class PersonalFrequencyBaseline:
    """User-own fit play-count baseline (strictly for RQ4 full_warm evaluation)."""

    def __init__(self) -> None:
        self._r_fit: sp.csr_matrix | None = None
        self.n_users: int | None = None
        self.n_items: int | None = None
        self.nnz: int | None = None
        self.fit_seconds: float | None = None
        self.peak_rss_mb: float | None = None

    def fit(self, play_counts_csr: sp.spmatrix) -> PersonalFrequencyBaseline:
        """Store a clean float32 CSR copy of the fit play-count matrix."""
        t0 = time.perf_counter()
        csr = validate_nonneg_csr(play_counts_csr, name="play_counts_csr")
        if csr.shape[0] <= 0 or csr.shape[1] <= 0:
            raise ValueError(f"play_counts_csr must have positive shape, got {csr.shape}")

        self._r_fit = csr
        self.n_users = int(csr.shape[0])
        self.n_items = int(csr.shape[1])
        self.nnz = int(csr.nnz)
        self.fit_seconds = float(time.perf_counter() - t0)
        self.peak_rss_mb = get_peak_rss_mb()
        return self

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        """Return per-user fit play counts as a float32 dense batch slice."""
        if self._r_fit is None or self.n_users is None or self.n_items is None:
            raise RuntimeError("PersonalFrequencyBaseline must be fitted before calling score_batch")
        users = _validate_user_indices(user_indices, n_users=self.n_users)
        if len(users) == 0:
            return np.empty((0, self.n_items), dtype=np.float32)
        return self._r_fit[users].toarray().astype(np.float32, copy=False)

    def get_metadata(self) -> dict[str, Any]:
        """Return JSON-serializable run-manifest metadata."""
        counts: dict[str, int] | None = None
        if self.n_users is not None and self.n_items is not None and self.nnz is not None:
            counts = {
                "fit_users": self.n_users,
                "fit_items": self.n_items,
                "fit_unique_pairs": self.nnz,
            }
        return {
            "model_name": "personal_frequency",
            "backend": "cpu",
            "rq_scope": ["rq4"],
            "hyperparams": {},
            "fit_seconds": self.fit_seconds,
            "peak_rss_mb": self.peak_rss_mb,
            "counts": counts,
            **collect_runtime_metadata(),
        }


class SparseItemKNNBaseline:
    """Memory-safe batched sparse ItemKNN baseline (cosine / BM25, binary / log1p)."""

    def __init__(
        self,
        k: int = 50,
        weighting: KNNWeightingType = "log1p",
        similarity: KNNSimilarityType = "cosine",
        k1: float = 1.2,
        b: float = 0.75,
        item_batch_size: int = 512,
        max_intermediate_bytes: int = 536_870_912,
    ) -> None:
        if isinstance(k, bool) or k <= 0:
            raise ValueError(f"k must be positive, got {k!r}")
        if weighting not in _VALID_KNN_WEIGHTINGS:
            raise ValueError(f"weighting must be one of {_VALID_KNN_WEIGHTINGS}, got {weighting!r}")
        if similarity not in _VALID_KNN_SIMILARITIES:
            raise ValueError(
                f"similarity must be one of {_VALID_KNN_SIMILARITIES}, got {similarity!r}"
            )
        if isinstance(k1, bool) or not np.isfinite(k1) or k1 < 0.0:
            raise ValueError(f"k1 must be finite and non-negative, got {k1!r}")
        if isinstance(b, bool) or not np.isfinite(b) or b < 0.0 or b > 1.0:
            raise ValueError(f"b must be finite and in [0, 1], got {b!r}")
        if isinstance(item_batch_size, bool) or item_batch_size <= 0:
            raise ValueError(f"item_batch_size must be positive, got {item_batch_size!r}")
        if isinstance(max_intermediate_bytes, bool) or max_intermediate_bytes <= 0:
            raise ValueError(
                f"max_intermediate_bytes must be positive, got {max_intermediate_bytes!r}"
            )

        self.k = int(k)
        self.weighting: KNNWeightingType = weighting
        self.similarity: KNNSimilarityType = similarity
        self.k1 = float(k1)
        self.b = float(b)
        self.item_batch_size = int(item_batch_size)
        self.max_intermediate_bytes = int(max_intermediate_bytes)
        self.effective_item_batch_size: int | None = None

        self._x_ui: sp.csr_matrix | None = None
        self._s: sp.csr_matrix | None = None
        self.n_users: int | None = None
        self.n_items: int | None = None
        self.nnz: int | None = None
        self.fit_seconds: float | None = None
        self.peak_rss_mb: float | None = None

    @property
    def similarity_matrix(self) -> sp.csr_matrix:
        """Return the fitted sparse I x I top-k similarity matrix."""
        if self._s is None:
            raise RuntimeError("SparseItemKNNBaseline must be fitted first")
        return self._s

    @property
    def weighted_matrix(self) -> sp.csr_matrix:
        """Return the weighted sparse U x I matrix used for scoring."""
        if self._x_ui is None:
            raise RuntimeError("SparseItemKNNBaseline must be fitted first")
        return self._x_ui

    def _build_weighted_ui(self, csr: sp.csr_matrix) -> sp.csr_matrix:
        if csr.nnz == 0:
            return sp.csr_matrix(csr.shape, dtype=np.float32)

        if self.weighting == "binary":
            w_data = np.ones(csr.nnz, dtype=np.float32)
        else:
            w_data = np.log1p(csr.data.astype(np.float64)).astype(np.float32)

        if not np.all(np.isfinite(w_data)):
            raise ValueError("Weighted item-KNN entries overflowed float32 to non-finite")
        x_ui = sp.csr_matrix(
            (w_data, csr.indices.copy(), csr.indptr.copy()),
            shape=csr.shape,
            dtype=np.float32,
        )
        x_ui.eliminate_zeros()
        x_ui.sort_indices()
        return x_ui

    def _build_item_feature_matrix(self, x_ui: sp.csr_matrix) -> sp.csr_matrix:
        """Build item x user float32 CSR vectors for cosine or Robertson-Sparck Jones BM25."""
        x_iu = x_ui.T.tocsr()
        n_items, n_users = x_iu.shape
        if x_iu.nnz == 0:
            return x_iu

        if self.similarity == "cosine":
            sq_norms = np.asarray(x_iu.power(2).sum(axis=1)).ravel().astype(np.float64)
            norms = np.sqrt(sq_norms)
            safe_norms = np.where(norms > 0.0, norms, 1.0)
            row_counts = np.diff(x_iu.indptr)
            row_ids = np.repeat(np.arange(n_items, dtype=np.int64), row_counts)
            normed_data = (x_iu.data.astype(np.float64) / safe_norms[row_ids]).astype(np.float32)
            w_iu = sp.csr_matrix(
                (normed_data, x_iu.indices.copy(), x_iu.indptr.copy()),
                shape=(n_items, n_users),
                dtype=np.float32,
            )
            w_iu.eliminate_zeros()
            return w_iu

        # BM25 item weighting (items as documents, users as terms) using RSJ non-negative IDF.
        coo = x_iu.tocoo()
        df_u = np.bincount(coo.col, minlength=n_users).astype(np.float64)
        idf_u = np.log1p((float(n_items) - df_u + 0.5) / (df_u + 0.5))

        row_sums = np.asarray(x_iu.sum(axis=1)).ravel().astype(np.float64)
        avg_len = float(np.mean(row_sums))
        if avg_len <= 0.0:
            return sp.csr_matrix((n_items, n_users), dtype=np.float32)

        length_norm = (1.0 - self.b) + self.b * (row_sums / avg_len)
        d = coo.data.astype(np.float64)
        denom = np.maximum(self.k1 * length_norm[coo.row] + d, 1e-12)
        bm25_data = (d * (self.k1 + 1.0) / denom * idf_u[coo.col]).astype(np.float32)
        w_iu = sp.csr_matrix((bm25_data, (coo.row, coo.col)), shape=(n_items, n_users), dtype=np.float32)
        w_iu.eliminate_zeros()
        return w_iu

    def fit(self, play_counts_csr: sp.spmatrix) -> SparseItemKNNBaseline:
        """Build weighted U x I matrix and batched top-k sparse I x I similarity matrix."""
        t0 = time.perf_counter()
        csr = validate_nonneg_csr(play_counts_csr, name="play_counts_csr")
        n_users, n_items = csr.shape
        if n_users <= 0 or n_items <= 0:
            raise ValueError(f"play_counts_csr must have positive shape, got {csr.shape}")

        x_ui = self._build_weighted_ui(csr)
        w_iu = self._build_item_feature_matrix(x_ui)
        w_ui = w_iu.T.tocsr()

        worst_case_bytes_per_row = n_items * 8 + 8
        if worst_case_bytes_per_row + 8 > self.max_intermediate_bytes:
            raise ValueError(
                f"Single item similarity row ({worst_case_bytes_per_row + 8} bytes worst-case) "
                f"exceeds max_intermediate_bytes ({self.max_intermediate_bytes})"
            )
        effective_batch_size = min(
            self.item_batch_size,
            max(1, (self.max_intermediate_bytes - 8) // worst_case_bytes_per_row),
        )
        self.effective_item_batch_size = int(effective_batch_size)

        col_indptr = np.zeros(n_items + 1, dtype=np.int64)
        nbr_chunks: list[np.ndarray] = []
        val_chunks: list[np.ndarray] = []

        for start in range(0, n_items, effective_batch_size):
            end = min(start + effective_batch_size, n_items)
            # Sparse (batch x U) @ (U x I) -> sparse (batch x I), never densified.
            sim_chunk = (w_iu[start:end] @ w_ui).tocsr()
            chunk_bytes = int(
                sim_chunk.data.nbytes + sim_chunk.indices.nbytes + sim_chunk.indptr.nbytes
            )
            if chunk_bytes > self.max_intermediate_bytes:
                raise ValueError(
                    f"Sparse similarity chunk ({chunk_bytes} bytes) exceeds "
                    f"max_intermediate_bytes ({self.max_intermediate_bytes})"
                )
            for local_row in range(end - start):
                target_item = start + local_row
                p0 = int(sim_chunk.indptr[local_row])
                p1 = int(sim_chunk.indptr[local_row + 1])
                if p1 > p0:
                    top_nbrs, top_vals = _select_topk_offdiag_neighbors(
                        sim_chunk.indices[p0:p1],
                        sim_chunk.data[p0:p1],
                        target_item=target_item,
                        k=self.k,
                    )
                else:
                    top_nbrs = np.empty(0, dtype=np.int32)
                    top_vals = np.empty(0, dtype=np.float32)

                if top_nbrs.size > 0:
                    nbr_chunks.append(top_nbrs)
                    val_chunks.append(top_vals)
                col_indptr[target_item + 1] = col_indptr[target_item] + int(top_nbrs.size)

        all_nbrs = np.concatenate(nbr_chunks) if nbr_chunks else np.empty(0, dtype=np.int32)
        all_vals = np.concatenate(val_chunks) if val_chunks else np.empty(0, dtype=np.float32)

        # Each column j stores up to k off-diagonal neighbors of target item j.
        s_csc = sp.csc_matrix((all_vals, all_nbrs, col_indptr), shape=(n_items, n_items), dtype=np.float32)
        s_csr = s_csc.tocsr()
        s_csr.eliminate_zeros()
        s_csr.sort_indices()

        self._x_ui = x_ui
        self._s = s_csr
        self.n_users = int(n_users)
        self.n_items = int(n_items)
        self.nnz = int(csr.nnz)
        self.fit_seconds = float(time.perf_counter() - t0)
        self.peak_rss_mb = get_peak_rss_mb()
        return self

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        """Compute item-KNN scores for a user batch via sparse (batch x I) @ S."""
        if self._x_ui is None or self._s is None or self.n_users is None or self.n_items is None:
            raise RuntimeError("SparseItemKNNBaseline must be fitted before calling score_batch")
        users = _validate_user_indices(user_indices, n_users=self.n_users)
        if len(users) == 0:
            return np.empty((0, self.n_items), dtype=np.float32)
        return (self._x_ui[users] @ self._s).toarray().astype(np.float32, copy=False)

    def get_metadata(self) -> dict[str, Any]:
        """Return JSON-serializable run-manifest metadata."""
        counts: dict[str, int] | None = None
        if self.n_users is not None and self.n_items is not None and self.nnz is not None:
            counts = {
                "fit_users": self.n_users,
                "fit_items": self.n_items,
                "fit_unique_pairs": self.nnz,
                "similarity_nnz": int(self._s.nnz) if self._s is not None else 0,
            }
        return {
            "model_name": f"item_knn_{self.similarity}_{self.weighting}",
            "backend": "cpu",
            "hyperparams": {
                "k": self.k,
                "weighting": self.weighting,
                "similarity": self.similarity,
                "k1": self.k1,
                "b": self.b,
                "item_batch_size": self.item_batch_size,
                "max_intermediate_bytes": self.max_intermediate_bytes,
                "effective_item_batch_size": self.effective_item_batch_size,
            },
            "fit_seconds": self.fit_seconds,
            "peak_rss_mb": self.peak_rss_mb,
            "counts": counts,
            **collect_runtime_metadata(),
        }
