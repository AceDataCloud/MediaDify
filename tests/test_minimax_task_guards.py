import json

import dify_plugin  # noqa: F401 - patch before HTTP imports
import pytest
import requests

from tools.client import AceMediaClient, AceMediaError


def response(body, status=200):
    result = requests.Response()
    result.status_code = status
    result._content = json.dumps(body).encode()
    result.close = lambda: None
    return result


def test_list_tasks_is_read_only_and_returns_the_list(monkeypatch):
    calls = []

    def send(*args, **kwargs):
        calls.append(kwargs)
        return response({"items": [{"id": "task-1"}]})

    monkeypatch.setattr(requests, "request", send)
    result = AceMediaClient("token").invoke("minimax_list_tasks", {"limit": 2})
    assert len(calls) == 1
    assert calls[0]["json"] == {"action": "retrieve_batch", "limit": 2}
    assert result["success"] and result["result"]["items"][0]["id"] == "task-1"


@pytest.mark.parametrize("action", ["retrieve", "delete"])
def test_list_tool_rejects_other_actions_before_network(monkeypatch, action):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("request escaped"))
    with pytest.raises(ValueError, match="List Tasks only lists"):
        AceMediaClient("token").invoke(
            "minimax_list_tasks", {"action": action, "id": "task-1", "confirm": True}
        )


@pytest.mark.parametrize(
    "parameters",
    [
        {"confirm": True},
        {"id": "   ", "confirm": True},
        {"ids": '["task-1"]', "confirm": True},
        {"id": "task-1"},
        {"id": "task-1", "confirm": False},
        {"id": "task-1", "ids": '["task-2"]', "confirm": True},
    ],
)
def test_delete_requires_one_id_and_explicit_confirmation_before_network(monkeypatch, parameters):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("request escaped"))
    with pytest.raises(ValueError):
        AceMediaClient("token").invoke("minimax_delete_task", parameters)


def test_confirmed_delete_sends_one_trimmed_id_without_retry(monkeypatch):
    calls = []

    def fail(*args, **kwargs):
        calls.append(kwargs)
        raise requests.Timeout("fixture")

    monkeypatch.setattr(requests, "request", fail)
    with pytest.raises(AceMediaError):
        AceMediaClient("token").invoke("minimax_delete_task", {"id": "  task-1  ", "confirm": True})
    assert len(calls) == 1
    assert calls[0]["json"] == {"action": "delete", "id": "task-1"}


@pytest.mark.parametrize(
    "content",
    [
        [{"type": "image_url", "image_url": {"url": "https://example.com/image.png"}}],
        [{"type": "text", "text": "   "}],
    ],
)
def test_generation_requires_nonempty_text_before_network(monkeypatch, content):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("request escaped"))
    with pytest.raises(ValueError, match="non-empty text"):
        AceMediaClient("token").invoke("minimax_generate_video", {"content": content})


def test_generation_rejects_mixed_frame_and_reference_media_before_network(monkeypatch):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("request escaped"))
    content = [
        {"type": "text", "text": "A scene"},
        {"type": "image_url", "image_url": {"url": "https://example.com/first.png"}},
        {
            "type": "video_url",
            "video_url": {"url": "https://example.com/ref.mp4"},
            "role": "reference_video",
        },
    ]
    with pytest.raises(ValueError, match="cannot be mixed"):
        AceMediaClient("token").invoke("minimax_generate_video", {"content": content})


def test_text_generation_rejects_adaptive_ratio_before_network(monkeypatch):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("request escaped"))
    with pytest.raises(ValueError, match="non-adaptive"):
        AceMediaClient("token").invoke(
            "minimax_generate_video",
            {"content": [{"type": "text", "text": "A scene"}], "ratio": "adaptive"},
        )
