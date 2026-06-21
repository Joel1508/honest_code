from unittest.mock import patch, Mock

import pytest
import requests

from code.fetch import fetch_with_retry


def make_response(status_code=200, text="ok"):
    response = Mock()
    response.status_code = status_code
    response.text = text
    return response


@patch("code.fetch.requests.get")
def test_success_on_first_try(mock_get):
    response = make_response()
    mock_get.return_value = response
    result = fetch_with_retry("http://example.com")
    assert result is response
    assert mock_get.call_count == 1


@patch("code.fetch.requests.get")
def test_retries_until_success(mock_get):
    response = make_response()
    mock_get.side_effect = [
        requests.Timeout(),
        requests.Timeout(),
        response,
    ]
    result = fetch_with_retry("http://example.com", max_retries=3)
    assert result is response
    assert mock_get.call_count == 3


@patch("code.fetch.requests.get")
def test_raises_after_exhausting_retries(mock_get):
    mock_get.side_effect = [
        requests.Timeout(),
        requests.Timeout(),
        requests.Timeout(),
    ]
    with pytest.raises(requests.Timeout):
        fetch_with_retry("http://example.com", max_retries=3)
    assert mock_get.call_count == 3


@patch("code.fetch.requests.get")
def test_retries_on_connection_error(mock_get):
    response = make_response()
    mock_get.side_effect = [
        requests.ConnectionError(),
        response,
    ]
    result = fetch_with_retry("http://example.com", max_retries=3)
    assert result is response
    assert mock_get.call_count == 2
