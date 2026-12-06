
import httpx


def check_health(base_url: str) -> dict:
    """
    Checks the health endpoint of a monitored application.
    Sentinel independently discovers whether the app is healthy.
    """

    health_url = f"{base_url.rstrip('/')}/health"

    try:
        response = httpx.get(health_url, timeout=5)

        try:
            body = response.json()
        except ValueError:
            body = {"message": response.text[:500]}

        return {
            "reachable": True,
            "healthy": response.status_code == 200,
            "http_status": response.status_code,
            "details": body
        }

    except httpx.RequestError as error:
        return {
            "reachable": False,
            "healthy": False,
            "http_status": None,
            "details": {"error": str(error)}
        }
