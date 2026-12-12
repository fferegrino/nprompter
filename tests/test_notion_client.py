from unittest.mock import Mock, patch

import pytest

from nprompter.api.notion_client import NotionClient, build_filter_query


def response(**body):
    return Mock(json=Mock(return_value=body))


@patch("nprompter.api.notion_client.requests.post")
def test_get_pages_keeps_filter_across_batches(post):
    client = NotionClient("key", "version")
    post.side_effect = [
        response(results=[{"id": "a"}], has_more=True, next_cursor="first"),
        response(results=[{"id": "b"}], has_more=True, next_cursor="second"),
        response(results=[{"id": "c"}], has_more=False, next_cursor=None),
    ]

    pages = client.get_pages("source", "Status", "Published")

    assert [page["id"] for page in pages] == ["a", "b", "c"]
    query = build_filter_query([("Status", "equals", "Published")])
    assert [call.kwargs["json"] for call in post.call_args_list] == [
        query,
        {**query, "start_cursor": "first"},
        {**query, "start_cursor": "second"},
    ]


@patch("nprompter.api.notion_client.requests.post")
def test_get_pages_propagates_later_errors(post):
    post.side_effect = [
        response(results=[{"id": "a"}], has_more=True, next_cursor="first"),
        response(object="error", code="validation_error", message="Invalid cursor"),
    ]

    with pytest.raises(ValueError, match="validation_error - Invalid cursor"):
        NotionClient("key", "version").get_pages("source", "Status", "Published")


@patch("nprompter.api.notion_client.requests.post")
def test_get_pages_rejects_missing_cursor(post):
    post.return_value = response(results=[], has_more=True, next_cursor=None)
    with pytest.raises(ValueError, match="next_cursor"):
        NotionClient("key", "version").get_pages("source", "Status", "Published")
    post.assert_called_once()
