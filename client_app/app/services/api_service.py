import requests

from flask import current_app, session


def call_api(
    method,
    endpoint,
    payload=None,
    params=None,
    authenticated=True
):
    headers = {
        "Accept": "application/json"
    }

    if authenticated:
        token = session.get("access_token")

        if not token:
            return {
                "success": False,
                "message": "Please log in again."
            }, 401

        headers["Authorization"] = f"Bearer {token}"

    url = (
        current_app.config["API_BASE_URL"]
        + endpoint
    )

    try:
        response = requests.request(
            method=method,
            url=url,
            json=payload,
            params=params,
            headers=headers,
            timeout=current_app.config["API_TIMEOUT"],
            allow_redirects=False
        )

        try:
            result = response.json()
        except ValueError:
            current_app.logger.error(
                "event=invalid_api_response"
            )

            return {
                "success": False,
                "message": "Invalid response from the API."
            }, 502

        if not isinstance(result, dict):
            raise ValueError("Invalid API response")

        if response.status_code == 401 and authenticated:
            session.clear()

        return result, response.status_code

    except requests.Timeout:
        current_app.logger.warning(
            "event=api_timeout"
        )

        return {
            "success": False,
            "message": "The server took too long to respond."
        }, 504

    except requests.RequestException:
        current_app.logger.error(
            "event=api_connection_failed"
        )

        return {
            "success": False,
            "message": "The API service is unavailable."
        }, 503

    except ValueError:
        current_app.logger.error(
            "event=invalid_api_response"
        )

        return {
            "success": False,
            "message": "Invalid response from the API."
        }, 502