
import json

from sentinel.database.connection import get_connection
from sentinel.intelligence.investigator import investigate_incident
from sentinel.intelligence.report_store import save_investigation


connection = get_connection()

try:
    incident_row = connection.execute("""
        SELECT *
        FROM incidents
        WHERE type = 'APPLICATION_UNHEALTHY'
        ORDER BY started_at DESC
        LIMIT 1
    """).fetchone()

finally:
    connection.close()


if incident_row is None:
    raise RuntimeError(
        "No incident found. Simulate an application failure first."
    )


incident = dict(incident_row)
incident["evidence"] = json.loads(
    incident["evidence"] or "{}"
)

# Reconstruct the evidence from the recorded incident.
snapshot = {
    "timestamp": incident["last_seen_at"],
    "application": "http://127.0.0.1:8001",
    "health": {
        "reachable": True,
        "healthy": False,
        "http_status": 503,
        "details": incident["evidence"]
    },
    "metrics": {}
}

print("Investigating incident:", incident["id"])

result = investigate_incident(incident, snapshot)

save_investigation(incident["id"], result)

print("\nAI INVESTIGATION REPORT")
print(json.dumps(result["report"], indent=2))

print("\nTOKEN / COST USAGE")
print(result["usage"])

print("\nInvestigation saved successfully.")
