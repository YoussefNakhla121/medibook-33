"""HTTP calls from the Billing Service to Doctor & Schedule and Patient."""
import requests

import config


class ServiceUnavailable(Exception):
    """The service we depend on is down or timed out."""


def call(method, base_url, path, payload=None):
    """Return (status_code, body). Raise ServiceUnavailable on transport error."""
    url = base_url + path
    try:
        if method == "GET":
            response = requests.get(url, timeout=config.REQUEST_TIMEOUT)
        elif method == "POST":
            response = requests.post(url, json=payload, timeout=config.REQUEST_TIMEOUT)
        elif method == "PUT":
            response = requests.put(url, json=payload, timeout=config.REQUEST_TIMEOUT)
        else:
            raise ValueError("unsupported method %s" % method)
    except requests.RequestException:
        raise ServiceUnavailable(base_url)
    try:
        return response.status_code, response.json()
    except ValueError:
        return response.status_code, None
