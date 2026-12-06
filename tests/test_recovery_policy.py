from sentinel.recovery.policies import (
    validate_recovery_action,
    requires_human_approval
)


def main():
    actions = [
        "restart_container",
        "check_health",
        "collect_diagnostics",
        "delete_database",
        "execute_shell_command"
    ]

    for action in actions:
        decision = validate_recovery_action(action)

        print("-" * 50)
        print("Action:", action)
        print("Allowed:", decision.allowed)
        print("Reason:", decision.reason)

        if decision.allowed:
            print(
                "Requires approval:",
                requires_human_approval(action)
            )


if __name__ == "__main__":
    main()