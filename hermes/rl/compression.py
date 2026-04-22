"""Trajectory compression. zstd if available, gzip fallback — keeps batches
portable without forcing a C dependency."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

try:
    import zstandard  # type: ignore

    _HAS_ZSTD = True
except ModuleNotFoundError:
    _HAS_ZSTD = False


def compress_trajectory(jsonl_path: Path, out_path: Path | None = None) -> Path:
    data = jsonl_path.read_bytes()
    out = out_path or jsonl_path.with_suffix(jsonl_path.suffix + (".zst" if _HAS_ZSTD else ".gz"))
    if _HAS_ZSTD:
        cctx = zstandard.ZstdCompressor(level=19)
        out.write_bytes(cctx.compress(data))
    else:
        out.write_bytes(gzip.compress(data, compresslevel=9))
    return out


def decompress_trajectory(path: Path) -> list[dict]:
    raw = path.read_bytes()
    if path.suffix == ".zst" and _HAS_ZSTD:
        raw = zstandard.ZstdDecompressor().decompress(raw)
    elif path.suffix == ".gz":
        raw = gzip.decompress(raw)
    return [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
