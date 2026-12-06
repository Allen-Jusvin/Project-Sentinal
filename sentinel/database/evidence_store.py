
import json

from sentinel.database.connection import (
    get_connection,
    initialize_database
)


def save_snapshot(snapshot: dict, incident_ids: set[str]) -> None:
    """
    Save a monitoring snapshot for each associated incident.
    Snapshots without an incident are skipped for now.
    """

    if not incident_ids:
        return

    initialize_database()

    health = snapshot.get("health", {})
    metrics = snapshot.get("metrics", {})

    with get_connection() as connection:
        for incident_id in incident_ids:
            connection.execute(
                """
                INSERT INTO monitoring_snapshots (
                    timestamp,
                    application,
                    health_reachable,
                    health_healthy,
                    http_status,
                    health_details,
                    metrics,
                    incident_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot.get("timestamp"),
                    snapshot.get("application", ""),
                    int(health.get("reachable", False)),
                    int(health.get("healthy", False)),
                    health.get("http_status"),
                    json.dumps(health.get("details", {})),
                    json.dumps(metrics),
                    incident_id
                )
            )

        connection.commit()


def get_incident_evidence(incident_id: str) -> list[dict]:
    """
    Retrieve all monitoring snapshots associated with an incident.
    """

    initialize_database()

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                timestamp,
                application,
                health_reachable,
                health_healthy,
                http_status,
                health_details,
                metrics
            FROM monitoring_snapshots
            WHERE incident_id = ?
            ORDER BY timestamp ASC
            """,
            (incident_id,)
        ).fetchall()

    evidence = []

    for row in rows:
        evidence.append({
            "timestamp": row["timestamp"],
            "application": row["application"],
            "health": {
                "reachable": bool(row["health_reachable"]),
                "healthy": bool(row["health_healthy"]),
                "http_status": row["http_status"],
                "details": json.loads(row["health_details"])
            },
            "metrics": json.loads(row["metrics"])
        })

    return evidence
