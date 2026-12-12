"""Run dbt for this project with the right folders and data path.

    .venv\\Scripts\\python -m airtrace.warehouse.dbt_run build        # DuckDB (dev)
    python -m airtrace.warehouse.dbt_run build --target prod         # BigQuery

Why a wrapper? It always points dbt at `dbt/` and passes the data folder as an
absolute path, so it works from any directory. It also calls dbt through Python,
which avoids Windows blocking the `dbt.exe` launcher on some machines.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from airtrace.common.config import get_settings

ROOT = Path(__file__).resolve().parents[3]
DBT_DIR = ROOT / "dbt"


def main(argv: list[str] | None = None) -> int:
    from dbt.cli.main import dbtRunner

    args = list(sys.argv[1:] if argv is None else argv) or ["build"]
    settings = get_settings()
    os.environ["AIRTRACE_DATA_DIR"] = settings.data_dir.resolve().as_posix()
    if settings.gcp_project_id:  # read from .env, so dbt's profile can use it
        os.environ.setdefault("GCP_PROJECT_ID", settings.gcp_project_id)
    if "--project-dir" not in args:
        args += ["--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    result = dbtRunner().invoke(args)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
