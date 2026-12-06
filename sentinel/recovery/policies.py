
from dataclasses import dataclass


@dataclass
class PolicyDecision:
    allowed: bool
    action: str
    reason: str


# Only explicitly defined actions can be executed.
ALLOWED_ACTIONS = {
    "restart_container": {
        "requires_approval": True,
        "description": "Restart the monitored application container."
    },
    "check_health": {
        "requires_approval": False,
        "description": "Check whether the monitored application is healthy."
    },
    "collect_diagnostics": {
        "requires_approval": False,
        "description": "Collect application health and monitoring metrics."
    }
}


def validate_recovery_action(action: str) -> PolicyDecision:
    """
    Validate a proposed recovery action against the allowlist.

    The AI cannot introduce arbitrary executable actions.
    """

    if not isinstance(action, str) or not action:
        return PolicyDecision(
            allowed=False,
            action=str(action),
            reason="Invalid recovery action."
        )

    if action not in ALLOWED_ACTIONS:
        return PolicyDecision(
            allowed=False,
            action=action,
            reason="Action is not present in the recovery allowlist."
        )

    return PolicyDecision(
        allowed=True,
        action=action,
        reason="Action is permitted by the recovery policy."
    )


def requires_human_approval(action: str) -> bool:
    """
    Determine whether an allowed action requires approval.
    """

    policy = ALLOWED_ACTIONS.get(action)

    if policy is None:
        return True

    return policy["requires_approval"]
