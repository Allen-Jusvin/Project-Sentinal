
import json

from sentinel.database.connection import get_connection


def _parse_json(value, default=None):
    """
    Safely decode JSON stored in SQLite.

    Returns the default value if the stored JSON is missing
    or invalid.
    """

    if value is None:
        return default

    try:
        return json.loads(value)

    except (json.JSONDecodeError, TypeError):
        return default


def get_investigation_history(incident_id: str) -> list[dict]:
    """
    Retrieve all AI investigations associated with an incident.

    Results are returned in chronological order.

    Each investigation contains:
        - investigation_id
        - incident_id
        - investigated_at
        - stage
        - model
        - report
        - usage
    """

    if not isinstance(incident_id, str) or not incident_id.strip():
        raise ValueError("A valid incident ID is required.")

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                investigation_id,
                incident_id,
                investigated_at,
                stage,
                model,
                report,
                usage
            FROM investigations
            WHERE incident_id = ?
            ORDER BY investigated_at ASC, investigation_id ASC
        """, (incident_id,)).fetchall()

    history = []

    for row in rows:

        investigation = {
            "investigation_id": row["investigation_id"],
            "incident_id": row["incident_id"],
            "investigated_at": row["investigated_at"],
            "stage": row["stage"] or "unknown",
            "model": row["model"],
            "report": _parse_json(row["report"], default={}),
            "usage": _parse_json(row["usage"], default=None)
        }

        history.append(investigation)

    return history


def get_latest_investigation(incident_id: str) -> dict | None:
    """
    Retrieve the most recent AI investigation for an incident.

    Returns None if no investigation exists.
    """

    history = get_investigation_history(incident_id)

    if not history:
        return None

    return history[-1]
