
import json
from datetime import datetime, timezone
from uuid import uuid4

from sentinel.database.connection import (
    get_connection,
    initialize_database
)


def current_time():
    return datetime.now(timezone.utc).isoformat()


class IncidentManager:
    def __init__(self):
        initialize_database()

        self.active_incidents = {}
        self.incident_history = []

        self._load_incidents()

    def _load_incidents(self):
        connection = get_connection()

        try:
            rows = connection.execute(
                "SELECT * FROM incidents ORDER BY started_at"
            ).fetchall()

            for row in rows:
                incident = dict(row)
                incident["evidence"] = json.loads(
                    incident["evidence"] or "{}"
                )

                self.incident_history.append(incident)

                if incident["status"] == "OPEN":
                    self.active_incidents[incident["type"]] = incident

        finally:
            connection.close()

    def _record_event(self, event_type, incident):
        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO incident_events (
                    incident_id,
                    event_type,
                    event_time,
                    details
                )
                VALUES (?, ?, ?, ?)
            """, (
                incident["id"],
                event_type,
                current_time(),
                json.dumps(incident)
            ))

            connection.commit()

        finally:
            connection.close()

    def process(self, detection_result: dict) -> list:
        current_incident_types = {
            item["type"]: item
            for item in detection_result["incidents"]
        }

        events = []

        # Create new incidents or update existing incidents.
        for incident_type, incident_data in current_incident_types.items():

            if incident_type not in self.active_incidents:
                now = current_time()

                incident = {
                    "id": str(uuid4()),
                    "type": incident_type,
                    "severity": incident_data["severity"],
                    "status": "OPEN",
                    "started_at": now,
                    "last_seen_at": now,
                    "resolved_at": None,
                    "occurrences": 1,
                    "evidence": incident_data["evidence"]
                }

                connection = get_connection()

                try:
                    connection.execute("""
                        INSERT INTO incidents (
                            id, type, severity, status,
                            started_at, last_seen_at,
                            resolved_at, occurrences, evidence
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        incident["id"],
                        incident["type"],
                        incident["severity"],
                        incident["status"],
                        incident["started_at"],
                        incident["last_seen_at"],
                        incident["resolved_at"],
                        incident["occurrences"],
                        json.dumps(incident["evidence"])
                    ))

                    connection.commit()

                finally:
                    connection.close()

                self.active_incidents[incident_type] = incident
                self.incident_history.append(incident)

                self._record_event("INCIDENT_CREATED", incident)

                events.append({
                    "event": "INCIDENT_CREATED",
                    "incident": incident
                })

            else:
                incident = self.active_incidents[incident_type]

                incident["last_seen_at"] = current_time()
                incident["occurrences"] += 1
                incident["evidence"] = incident_data["evidence"]

                connection = get_connection()

                try:
                    connection.execute("""
                        UPDATE incidents
                        SET last_seen_at = ?,
                            occurrences = ?,
                            evidence = ?
                        WHERE id = ?
                    """, (
                        incident["last_seen_at"],
                        incident["occurrences"],
                        json.dumps(incident["evidence"]),
                        incident["id"]
                    ))

                    connection.commit()

                finally:
                    connection.close()

                self._record_event("INCIDENT_UPDATED", incident)

                events.append({
                    "event": "INCIDENT_UPDATED",
                    "incident": incident
                })

        
        # Resolve incidents no longer detected.
        recovered_types = (
            set(self.active_incidents)
            - set(current_incident_types)
        )

        for incident_type in recovered_types:
            incident = self.active_incidents.pop(incident_type)

            incident["status"] = "RESOLVED"
            incident["resolved_at"] = current_time()

            connection = get_connection()

            try:
                # 1. Update the incident.
                connection.execute("""
                    UPDATE incidents
                    SET status = ?,
                        resolved_at = ?
                    WHERE id = ?
                """, (
                    incident["status"],
                    incident["resolved_at"],
                    incident["id"]
                ))

                # 2. Find approvals that are no longer valid.
                pending_approvals = connection.execute("""
                    SELECT approval_id
                    FROM recovery_approvals
                    WHERE incident_id = ?
                      AND status IN ('PENDING', 'APPROVED')
                """, (incident["id"],)).fetchall()

                invalidated_ids = [
                    row["approval_id"]
                    for row in pending_approvals
                ]

                # 3. Invalidate those approvals.
                if invalidated_ids:
                    connection.execute("""
                        UPDATE recovery_approvals
                        SET status = 'INVALIDATED'
                        WHERE incident_id = ?
                          AND status IN ('PENDING', 'APPROVED')
                    """, (incident["id"],))

                # 4. Record incident resolution.
                connection.execute("""
                    INSERT INTO incident_events (
                        incident_id,
                        event_type,
                        event_time,
                        details
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    incident["id"],
                    "INCIDENT_RESOLVED",
                    incident["resolved_at"],
                    json.dumps(incident)
                ))

                # 5. Record approval invalidation, if applicable.
                if invalidated_ids:
                    connection.execute("""
                        INSERT INTO incident_events (
                            incident_id,
                            event_type,
                            event_time,
                            details
                        )
                        VALUES (?, ?, ?, ?)
                    """, (
                        incident["id"],
                        "RECOVERY_APPROVALS_INVALIDATED",
                        current_time(),
                        json.dumps({
                            "count": len(invalidated_ids),
                            "approval_ids": invalidated_ids,
                            "reason": (
                                "The associated incident was resolved."
                            )
                        })
                    ))

                connection.commit()

            except Exception:
                connection.rollback()
                raise

            finally:
                connection.close()

            events.append({
                "event": "INCIDENT_RESOLVED",
                "incident": incident
            })

        return events
