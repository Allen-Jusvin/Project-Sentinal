
import json
import os
from datetime import datetime, timezone

from sentinel.database.connection import (
    get_connection,
    initialize_database
)


def save_investigation(
    incident_id: str,
    result: dict,
    stage: str = "unknown"
):
    """
    Save an AI investigation report to the database.

    Stages:
        initial  - First investigation after incident creation
        periodic - Re-investigation during an active incident
        final    - Final investigation after incident resolution
        unknown  - Legacy or unspecified investigation
    """

    initialize_database()

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO investigations (
                incident_id,
                investigated_at,
                report,
                model,
                usage,
                stage
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            incident_id,
            datetime.now(timezone.utc).isoformat(),
            json.dumps(result["report"]),
            os.getenv("ADAPTION_MODEL", "deepseek-v4-flash"),
            json.dumps(result["usage"]),
            stage.lower()
        ))

        connection.commit()
