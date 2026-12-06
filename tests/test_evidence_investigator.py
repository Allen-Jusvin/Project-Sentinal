
import json

from sentinel.database.connection import get_connection
from sentinel.database.evidence_store import get_incident_evidence
from sentinel.intelligence.investigator import investigate_incident


def main():
    # Retrieve the latest incident from SQLite.
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM incidents
            ORDER BY started_at DESC
            LIMIT 1
            """
        ).fetchone()

    if not row:
        print("No incidents found.")
        return

    incident = dict(row)

    # Check evidence before spending AI credits.
    evidence = get_incident_evidence(incident["id"])

    print("=" * 55)
    print("SENTINEL - EVIDENCE-BASED AI INVESTIGATION")
    print("=" * 55)

    print("Incident ID:", incident["id"])
    print("Incident type:", incident["type"])
    print("Incident status:", incident["status"])
    print("Evidence snapshots:", len(evidence))

    if not evidence:
        print("No evidence available. AI investigation skipped.")
        return

    print("\nSending complete evidence history to Adaption Labs...")

    result = investigate_incident(incident)

    print("\nAI INVESTIGATION REPORT")
    print("-" * 55)
    print(json.dumps(result["report"], indent=4))

    print("\nTOKEN USAGE")
    print("-" * 55)
    print(json.dumps(result["usage"], indent=4))

    print("\nInvestigation completed successfully.")


if __name__ == "__main__":
    main()
