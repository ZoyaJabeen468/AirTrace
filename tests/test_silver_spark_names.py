"""Fix 5: Silver files get stable names and reproducible bytes."""

from __future__ import annotations

import hashlib

import pyarrow as pa
import pyarrow.parquet as pq

from airtrace.silver.spark import stable_names


def _build(root, name):
    part = root / "t" / "year=2024"
    part.mkdir(parents=True)
    table = pa.table({"city": ["LHE", "KHI"] * 50, "pm": [float(i) for i in range(100)]})
    pq.write_table(table, part / f"part-00007-{name}.c000.zstd.parquet")
    (part / "_SUCCESS").write_text("")
    (part / ".part.crc").write_text("")
    return part


def test_same_rows_give_same_name_and_bytes(tmp_path):
    a, b = _build(tmp_path / "a", "x1"), _build(tmp_path / "b", "y2")
    stable_names(tmp_path / "a")
    stable_names(tmp_path / "b")
    fa, fb = sorted(a.iterdir()), sorted(b.iterdir())
    assert [f.name for f in fa] == [f.name for f in fb] == ["part-00000.parquet"]
    digest = [hashlib.sha256(f.read_bytes()).hexdigest() for f in (fa[0], fb[0])]
    assert digest[0] == digest[1]
    assert pq.read_table(fa[0]).num_rows == 100
