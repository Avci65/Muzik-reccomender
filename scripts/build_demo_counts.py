"""Convert Music4All-Onion userid_trackid_count.tsv.bz2 into a compact CSR .npz for the demo.

Usage: python scripts/build_demo_counts.py <userid_trackid_count.tsv.bz2> <out_dir>
The output stays local (data/ is gitignored); raw data is never committed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp


def main(src: str, out_dir: str) -> None:
    items: dict[str, int] = {}
    users: dict[int, int] = {}
    u_parts, i_parts, c_parts = [], [], []
    reader = pd.read_csv(
        src, sep="\t", compression="bz2", chunksize=4_000_000,
        dtype={"user_id": np.int32, "track_id": "category", "count": np.int32},
    )
    for chunk in reader:
        cat = chunk["track_id"].cat
        item_map = np.array([items.setdefault(t, len(items)) for t in cat.categories], np.int32)
        uniq, inv = np.unique(chunk["user_id"].to_numpy(), return_inverse=True)
        user_map = np.array([users.setdefault(int(x), len(users)) for x in uniq], np.int32)
        u_parts.append(user_map[inv])
        i_parts.append(item_map[cat.codes.to_numpy()])
        c_parts.append(chunk["count"].to_numpy(np.float32))
        print(f"rows={sum(map(len, u_parts)):,}", flush=True)
    m = sp.csr_matrix(
        (np.concatenate(c_parts), (np.concatenate(u_parts), np.concatenate(i_parts))),
        shape=(len(users), len(items)), dtype=np.float32,
    )
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    sp.save_npz(out / "counts.npz", m, compressed=False)
    (out / "item_ids.json").write_text(json.dumps(list(items)), encoding="utf-8")
    print("shape", m.shape, "nnz", m.nnz)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
