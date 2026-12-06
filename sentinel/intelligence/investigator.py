
import json

from sentinel.intelligence.adaption_client import ask_adaption
from sentinel.database.evidence_store import get_incident_evidence


INVESTIGATION_INSTRUCTIONS = """
You are Sentinel AI, an infrastructure reliability investigator.

Analyze the supplied incident and its complete monitoring evidence history.

Rules:
1. Use only the evidence provided.
2. Never claim that a suspected cause is confirmed without proof.
3. Distinguish observed facts from hypotheses.
4. Do not invent logs, metrics, services, or events.
5. Do not execute commands or perform recovery.
6. Recommend safe diagnostic steps.
7. Compare monitoring snapshots across time.
8. Identify changes between failure and recovery conditions.
9. Do not assume high system CPU or memory usage caused an application failure.
10. If evidence is insufficient, explicitly say so.
11. Treat the recovery snapshot as evidence of recovery, not proof of the root cause.

Return a valid JSON object with these fields:

{
    "summary": "Short incident summary",
    "observed_facts": [],
    "possible_root_causes": [
        {
            "cause": "Possible cause",
            "confidence": "LOW, MEDIUM, or HIGH",
            "reason": "Evidence supporting this hypothesis"
        }
    ],
    "impact": "Likely operational impact",
    "recommended_investigations": [],
    "recovery_recommendation": "Suggested next step",
    "human_approval_required": true
}

Return JSON only.
"""


def investigate_incident(
    incident: dict,
    snapshot: dict | None = None
) -> dict:

    incident_id = incident.get("id")

    if not incident_id:
        raise ValueError("Incident is missing its ID.")

    # Retrieve actual monitoring evidence from SQLite.
    evidence_history = get_incident_evidence(incident_id)

    # Backward compatibility: allow an explicitly supplied snapshot
    # if no persisted evidence exists.
    if not evidence_history and snapshot:
        evidence_history = [snapshot]

    if not evidence_history:
        raise ValueError(
            f"No monitoring evidence found for incident: {incident_id}"
        )

    evidence = {
        "incident": incident,
        "evidence_count": len(evidence_history),
        "monitoring_history": evidence_history,
        "latest_snapshot": evidence_history[-1]
    }

    response = ask_adaption(
        instructions=INVESTIGATION_INSTRUCTIONS,
        prompt=json.dumps(evidence, indent=2)
    )

    raw_text = response["text"].strip()

    # Handle models that wrap JSON in Markdown fences.
    if raw_text.startswith("```"):
        lines = raw_text.splitlines()
        raw_text = "\n".join(
            line for line in lines
            if not line.strip().startswith("```")
        )

    try:
        report = json.loads(raw_text)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"AI returned invalid JSON: {raw_text}"
        ) from error

    required_fields = {
        "summary",
        "observed_facts",
        "possible_root_causes",
        "impact",
        "recommended_investigations",
        "recovery_recommendation",
        "human_approval_required"
    }

    missing = required_fields - report.keys()

    if missing:
        raise ValueError(
            f"AI report is missing fields: {sorted(missing)}"
        )

    return {
        "report": report,
        "usage": response["usage"]
    }
