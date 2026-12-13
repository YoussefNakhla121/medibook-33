"""HTTP calls from the Patient Service to the services it depends on.

Ground rule 5: every call uses timeout=3 and a failure to reach the other
service is reported as 503 SERVICE_UNAVAILABLE by the caller, never as a crash.
"""
import requests

import config


class ServiceUnavailable(Exception):
    """The service we depend on is down, timed out or answered garbage."""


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
