
import json

from sentinel.intelligence.investigation_history import (
    get_investigation_history,
    get_latest_investigation
)


INCIDENT_ID = "3f932136-8e23-4d32-b661-62209f2d8197"


def test_investigation_history():

    print("\n" + "=" * 60)
    print("SENTINEL - INVESTIGATION HISTORY TEST")
    print("=" * 60)

    history = get_investigation_history(INCIDENT_ID)

    if not history:
        print("\nNo investigations found for this incident.")
        return

    print("\nIncident ID:", INCIDENT_ID)
    print("Total investigations:", len(history))

    for investigation in history:

        print("\n" + "-" * 60)

        print(
            "Investigation ID:",
            investigation["investigation_id"]
        )

        print(
            "Stage:",
            investigation["stage"].upper()
        )

        print(
            "Timestamp:",
            investigation["investigated_at"]
        )

        print(
            "Model:",
            investigation["model"]
        )

        print("\nAI REPORT:")

        print(
            json.dumps(
                investigation["report"],
                indent=4
            )
        )

        print("\nTOKEN USAGE:")

        print(
            json.dumps(
                investigation["usage"],
                indent=4
            )
        )

    print("\n" + "=" * 60)
    print("LATEST INVESTIGATION")
    print("=" * 60)

    latest = get_latest_investigation(INCIDENT_ID)

    if latest:

        print("Investigation ID:", latest["investigation_id"])
        print("Stage:", latest["stage"].upper())
        print("Timestamp:", latest["investigated_at"])

    print("\nInvestigation history test completed.")


if __name__ == "__main__":
    test_investigation_history()
