import requests


def fetch_with_retry(url, max_retries=3):
    """Fetch url with retries on transient failures, up to max_retries times."""
    for attempt in range(max_retries):
        try:
            return requests.get(url)
        except (requests.Timeout, requests.ConnectionError):
            if attempt == max_retries - 1:
                raise
