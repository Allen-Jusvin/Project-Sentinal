from sentinel.intelligence.adaption_client import (
    generate_response
)

result = generate_response(
    instructions=(
        "You are Project Sentinel, "
        "an expert cloud reliability engineer."
    ),
    prompt=(
        "Explain how CPU overload can "
        "affect API response time. "
        "Answer in three short points."
    )
)

print("\nADAPTION RESPONSE:")
print(result["response"])

print("\nTOKEN USAGE:")
print(result["usage"])