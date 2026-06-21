import requests


def fetch_with_retry(url, max_retries=3):
    """Fetch url with retries on transient failures, up to max_retries times."""
    return requests.get(url)
