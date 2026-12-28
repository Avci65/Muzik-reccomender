"""Download the public raw files of the study and put them where the split scripts and run_all.py expect them.

    python get_data.py [--out DIR] [--only lfm_beyms yambda music4all_onion] [--check]

Everything comes from the official pages (Zenodo, Hugging Face), about 6 GB in total. Each file is compared with the size
and checksum published there. A stopped download continues where it was, and finished files are skipped.
``--check`` only asks the servers for the file sizes and downloads nothing. Needs no extra packages.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ZENODO = "https://zenodo.org/api/records/{}/files/{}/content"
M4A, LFM = "15394646", "3784765"
# dataset: (path under --out, address, size in bytes, checksum as published)
FILES = {
    "lfm_beyms": [
        ("downloads/LFM-BeyMS.zip", ZENODO.format(LFM, "LFM-BeyMS.zip"), 3256927777, "md5:009f9e2104ce7566425de55060751b7b"),
    ],
    "yambda": [
        ("data/yambda/listens.parquet", "https://huggingface.co/datasets/yandex/yambda/resolve/main/flat/50m/listens.parquet",
         369110332, "sha256:eed9cbd094af1e189507d2f8132a0dc9653b90e65480125c7cdccd601e0592d1"),
    ],
    "music4all_onion": [
        ("data/music4all_onion/userid_trackid_timestamp.tsv.bz2", ZENODO.format(M4A, "userid_trackid_timestamp.tsv.bz2"), 2211449511, "md5:dfe82201036765f7463e6f3ce3d0f991"),
        ("music4all_onion/id_musicnn.tsv.bz2", ZENODO.format(M4A, "id_musicnn.tsv.bz2"), 24139143, "md5:080a17808e1e86c849f3a4d99ad72b64"),
        ("music4all_onion/id_mfcc_stats.tsv.bz2", ZENODO.format(M4A, "id_mfcc_stats.tsv.bz2"), 93757377, "md5:2f51d209823fe296aaf5eb0ce04113a9"),
        ("music4all_onion/id_genres_tf-idf.tsv.bz2", ZENODO.format(M4A, "id_genres_tf-idf.tsv.bz2"), 2963194, "md5:a742b5fa1d2e2ce780101773e57bb7f5"),
    ],
}
# file in the LFM-BeyMS archive: where it is needed (the split script reads the first path, run_all.py the others)
LFM_PARTS = {
    "LFM-BeyMS/dataset/events.csv": ["data/lfm_beyms/extracted/LFM-BeyMS/dataset/events.csv", "lfm_beyms/dataset/events.csv"],
    "LFM-BeyMS/creation/acoustic_features_lfm_id.tsv": ["lfm_beyms/creation/acoustic_features_lfm_id.tsv"],
}
BLOCK = 1 << 20
STEP = 200_000_000  # a progress line for every 200 MB


def request(url: str, start: int = 0, method: str = "GET"):
    headers = {"User-Agent": "beyond-listening-counts-data/1.1"}
    if start:
        headers["Range"] = f"bytes={start}-"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers, method=method), timeout=60)


def is_right(path: Path, size: int, checksum: str) -> bool:
    kind, wanted = checksum.split(":")
    if path.stat().st_size != size:
        return False
    digest = hashlib.new(kind)
    with path.open("rb") as file:
        while block := file.read(BLOCK):
            digest.update(block)
    return digest.hexdigest() == wanted


def download(target: Path, url: str, size: int, checksum: str) -> None:
    if target.is_file() and is_right(target, size, checksum):
        print(f"already there: {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    start = part.stat().st_size if part.is_file() else 0
    if start > size:
        start = 0
    if start < size:
        with request(url, start) as answer:
            if start and answer.status != 206:  # the server sends the whole file again
                start = 0
            done = start
            with part.open("ab" if start else "wb") as file:
                while block := answer.read(BLOCK):
                    file.write(block)
                    done += len(block)
                    if done // STEP > (done - len(block)) // STEP or done >= size:
                        print(f"{target.name}: {done / 1e6:,.0f} of {size / 1e6:,.0f} MB", flush=True)
    if part.stat().st_size < size:
        raise SystemExit(f"{target.name}: the connection ended early. Start the script again to continue.")
    if not is_right(part, size, checksum):
        part.unlink()
        raise SystemExit(f"{target.name}: the checksum differs from the published one; the file was removed. Start the script again.")
    part.replace(target)


def unpack_lfm(archive: Path, out: Path) -> None:
    """Take only the two files that are used; the archive also holds a 14 GB event file that is not needed."""
    with zipfile.ZipFile(archive) as z:
        for name, places in LFM_PARTS.items():
            first, size = out / places[0], z.getinfo(name).file_size
            if not first.is_file() or first.stat().st_size != size:
                first.parent.mkdir(parents=True, exist_ok=True)
                part = first.with_name(first.name + ".part")
                with z.open(name) as source, part.open("wb") as file:
                    shutil.copyfileobj(source, file, BLOCK)
                part.replace(first)
            for place in places[1:]:
                other = out / place
                if other.is_file() and other.stat().st_size == size:
                    continue
                other.parent.mkdir(parents=True, exist_ok=True)
                other.unlink(missing_ok=True)
                try:
                    os.link(first, other)  # the same file under a second name, no extra space
                except OSError:
                    shutil.copyfile(first, other)
            print(f"unpacked: {name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("."), help="working folder; later the --data-root of run_all.py")
    parser.add_argument("--only", nargs="+", choices=list(FILES), default=list(FILES))
    parser.add_argument("--check", action="store_true", help="compare the sizes on the servers, download nothing")
    args = parser.parse_args(argv)
    wanted = [(name, *row) for name in args.only for row in FILES[name]]
    if args.check:
        wrong = 0
        for name, path, url, size, _ in wanted:
            with request(url, method="HEAD") as answer:
                found = int(answer.headers.get("Content-Length") or -1)
            wrong += found != size
            print("ok     " if found == size else "DIFFERS", name, Path(path).name, f"{found:,} bytes")
        return 1 if wrong else 0
    missing = sum(size for _, path, _, size, _ in wanted if not (args.out / path).is_file())
    args.out.mkdir(parents=True, exist_ok=True)
    space = missing + (10**9 if "lfm_beyms" in args.only else 0)
    if shutil.disk_usage(args.out).free < space:
        raise SystemExit(f"Not enough disk space: about {space / 1e9:.1f} GB needed.")
    for _, path, url, size, checksum in wanted:
        download(args.out / path, url, size, checksum)
    if "lfm_beyms" in args.only:
        unpack_lfm(args.out / FILES["lfm_beyms"][0][0], args.out)
    print("Done. Next: build the splits, see README.md in this folder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
