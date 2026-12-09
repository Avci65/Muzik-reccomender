"""Fit-only feature preprocessing and discovery content hybrids."""

import bz2
import csv
from collections.abc import Callable
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from .taste import _eligible_items, _minmax, _positive_counts


def _normalize_rows(matrix: sp.csr_matrix) -> tuple[sp.csr_matrix, np.ndarray]:
    norms = np.sqrt(np.asarray(matrix.multiply(matrix).sum(axis=1)).ravel())
    valid = norms >= 1e-12
    factors = np.divide(1.0, norms, out=np.zeros_like(norms), where=valid)
    normalized = matrix.multiply(factors[:, None]).tocsr()
    normalized.eliminate_zeros()
    return normalized, valid


def _standardize_dense(
    values: np.ndarray, valid: np.ndarray, fit_mask: np.ndarray
) -> sp.csr_matrix:
    values = np.asarray(values, dtype=np.float64)
    observed = np.isfinite(values)
    valid = valid & (2 * (~observed).sum(axis=1) < values.shape[1])
    fit = valid & fit_mask
    if not fit.any():
        return sp.csr_matrix(values.shape, dtype=np.float64)

    fit_values = values[fit]
    fit_observed = observed[fit]
    counts = fit_observed.sum(axis=0)
    sums = np.sum(fit_values, axis=0, where=fit_observed)
    means = np.divide(sums, counts, out=np.zeros_like(sums), where=counts > 0)
    # Mean imputation becomes zero after centering and contributes zero variance.
    centered_fit = np.subtract(
        fit_values, means, out=np.zeros_like(fit_values), where=fit_observed
    )
    scale = np.sqrt(np.mean(centered_fit ** 2, axis=0))
    scale[scale < 1e-12] = 1.0
    centered = np.subtract(
        values, means, out=np.zeros_like(values),
        where=observed & valid[:, None] & (counts > 0),
    )
    return sp.csr_matrix(centered / scale)


def preprocess_content_features(
    dense_blocks: list[tuple[np.ndarray, np.ndarray]] | None,
    sparse_tfidf_blocks: list[tuple[sp.csr_matrix, np.ndarray]] | None,
    fit_item_mask: np.ndarray | None = None,
) -> tuple[sp.csr_matrix, np.ndarray]:
    """Fit dense scaling on fit items and concatenate unit-normalized blocks."""
    dense = dense_blocks or []
    sparse = sparse_tfidf_blocks or []
    blocks = [*dense, *sparse]
    n_items = len(fit_item_mask) if fit_item_mask is not None else (
        blocks[0][0].shape[0] if blocks else 0
    )
    fit = np.ones(n_items, dtype=bool) if fit_item_mask is None else np.asarray(
        fit_item_mask, dtype=bool
    )
    if fit.shape != (n_items,):
        raise ValueError("fit_item_mask must be a one-dimensional item vector")

    processed = []
    for index, (block, valid_mask) in enumerate(blocks):
        valid = np.asarray(valid_mask, dtype=bool)
        if block.ndim != 2 or block.shape[0] != n_items or valid.shape != (n_items,):
            raise ValueError("all content matrices and masks must share the item axis")
        if index < len(dense):
            prepared = _standardize_dense(block, valid, fit)
        else:
            prepared = sp.csr_matrix(block, dtype=np.float64, copy=True)
            prepared.data[~np.isfinite(prepared.data)] = 0.0
            prepared.sum_duplicates()
            prepared = prepared.multiply(valid[:, None]).tocsr()
        normalized, _ = _normalize_rows(prepared)
        processed.append(normalized)
    combined = sp.hstack(processed, format="csr") if processed else sp.csr_matrix(
        (n_items, 0), dtype=np.float64
    )
    return _normalize_rows(combined)


def load_music4all_tfidf_tsv_bz2(
    path: str | Path, item_id_to_idx: dict[str, int]
) -> tuple[sp.csr_matrix, np.ndarray]:
    """Stream Music4All TF-IDF rows into fit-aligned sparse coordinates."""
    n_items = len(item_id_to_idx)
    present = np.zeros(n_items, dtype=bool)
    chunks: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    rows: list[np.ndarray] = []
    columns: list[np.ndarray] = []
    data: list[np.ndarray] = []
    with bz2.open(path, "rt", encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, delimiter="\t")
        header = next(reader, [])
        if not header or header[0] != "id":
            raise ValueError("Music4All TF-IDF must have an 'id' first column")
        n_features = len(header) - 1
        for fields in reader:
            if not fields or fields[0] not in item_id_to_idx:
                continue
            item = item_id_to_idx[fields[0]]
            if not 0 <= item < n_items:
                raise ValueError("item_id_to_idx must use contiguous fit item indices")
            if present[item]:
                raise ValueError(f"Duplicate Music4All TF-IDF item ID: {fields[0]!r}")
            if len(fields) != n_features + 1:
                raise ValueError(f"Wrong number of TF-IDF columns on line {reader.line_num}")
            values = np.fromiter(
                (float(cell) if cell else 0.0 for cell in fields[1:]),
                dtype=np.float32,
                count=n_features,
            )
            indices = np.flatnonzero(np.isfinite(values) & (values != 0))
            rows.append(np.full(indices.size, item, dtype=np.intp))
            columns.append(indices)
            data.append(values[indices])
            present[item] = True
            if len(data) == 256:
                chunks.append(tuple(np.concatenate(part) for part in (rows, columns, data)))
                rows.clear()
                columns.clear()
                data.clear()
    if data:
        chunks.append(tuple(np.concatenate(part) for part in (rows, columns, data)))
    shape = (n_items, n_features)
    if not chunks:
        return sp.csr_matrix(shape, dtype=np.float32), present
    row_indices, col_indices, nonzeros = (
        np.concatenate(part) for part in zip(*chunks)
    )
    return sp.csr_matrix((nonzeros, (row_indices, col_indices)), shape=shape), present


class ContentHybridModel:
    """Blend normalized CF and content, with fit-only user profiles."""

    def __init__(
        self,
        base_cf_score_batch_fn: Callable[[np.ndarray], np.ndarray],
        fit_history: sp.csr_matrix,
        item_features: sp.csr_matrix,
        item_has_content: np.ndarray,
        gamma: float,
    ) -> None:
        self.base_cf_score_batch_fn = base_cf_score_batch_fn
        self.fit_history = _positive_counts(fit_history)
        self.item_has_content = np.asarray(item_has_content, dtype=bool)
        self.gamma = gamma
        n_items = self.fit_history.shape[1]
        if item_features.shape[0] != n_items or self.item_has_content.shape != (n_items,):
            raise ValueError("content features and validity must align with the fit item axis")
        if not 0.0 <= gamma <= 1.0:
            raise ValueError("gamma must be in [0.0, 1.0]")
        features = sp.csr_matrix(item_features, dtype=np.float64, copy=True)
        features.data[~np.isfinite(features.data)] = 0.0
        features.sum_duplicates()
        self.item_features = features.multiply(self.item_has_content[:, None]).tocsr()
        self.item_features.eliminate_zeros()

        log_history = self.fit_history.astype(np.float64, copy=True)
        np.log1p(log_history.data, out=log_history.data)
        weighted_profiles = (log_history @ self.item_features).tocsr()
        self.user_profiles, self.user_has_content = _normalize_rows(weighted_profiles)

    def valid_content_batch(self, user_indices: np.ndarray) -> np.ndarray:
        return self.user_has_content[user_indices, None] & self.item_has_content

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        result = np.full((len(user_indices), self.fit_history.shape[1]), -np.inf, np.float32)
        base = None
        if self.gamma < 1.0:
            base = np.asarray(self.base_cf_score_batch_fn(user_indices))
            if base.shape != result.shape:
                raise ValueError("CF scores must align with the batch users and fit items")
        for row, user in enumerate(user_indices):
            eligible = _eligible_items(self.fit_history, user)
            if base is not None:
                result[row, eligible] = _minmax(base[row, eligible].astype(np.float64))
            if self.gamma == 0.0 or not self.user_has_content[user]:
                continue
            valid = eligible & self.item_has_content
            n_valid = np.count_nonzero(valid)
            if n_valid <= 1:
                content = np.zeros(n_valid)
            else:
                similarities = (self.item_features @ self.user_profiles[user].T).tocoo()
                scores = np.zeros(self.fit_history.shape[1], dtype=np.float64)
                scores[similarities.row] = similarities.data
                content = _minmax(scores[valid])
            if base is None:
                result[row, valid] = content
            else:
                result[row, valid] = (
                    (1.0 - self.gamma) * result[row, valid] + self.gamma * content
                )
        return result
