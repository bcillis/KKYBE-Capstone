"""
Supabase DatabaseClient: insert one row per run into the `runs` table.
Schema handles UUIDs and timestamps (run_id UUID, run_start_time timestamptz, run_end_time timestamptz).
"""

import logging
import os
from typing import Any, Dict, Optional

from prototype.metrics.run_record import RunRecord

logger = logging.getLogger(__name__)

RUNS_TABLE = "runs"

# Env vars for Supabase (do not commit keys; use env or secrets)
SUPABASE_URL_ENV = "SUPABASE_URL"
SUPABASE_KEY_ENV = "SUPABASE_SERVICE_ROLE_KEY"


class DatabaseClient:
    """
    Client for persisting run metrics to Supabase.
    At the end of every run, insert exactly one row into `runs` with all metrics.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        key: Optional[str] = None,
        table: str = RUNS_TABLE,
    ):
        self.url = url or os.environ.get(SUPABASE_URL_ENV)
        self.key = key or os.environ.get(SUPABASE_KEY_ENV)
        self.table = table
        self._client: Any = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        if not self.url or not self.key:
            return None
        try:
            from supabase import create_client
            self._client = create_client(self.url, self.key)
            return self._client
        except ImportError:
            logger.debug("supabase package not installed")
            return None
        except Exception as e:
            logger.warning("Supabase client init failed: %s", e)
            return None

    def insert_run(self, record: RunRecord) -> bool:
        """
        Insert exactly one row into the `runs` table with all metrics from the run.
        Handles UUID (run_id) and timestamps (run_start_time, run_end_time).
        Returns True if insert succeeded, False if skipped or failed.
        """
        client = self._get_client()
        if client is None:
            logger.debug("Supabase not configured; skipping DB insert")
            return False
        row = record.to_runs_row()
        # Remove None values so Postgres can use column defaults if any
        row = {k: v for k, v in row.items() if v is not None}
        try:
            client.table(self.table).insert(row).execute()
            logger.info("Inserted run %s into %s", record.run_id, self.table)
            return True
        except Exception as e:
            logger.warning("Supabase insert failed: %s", e)
            return False
