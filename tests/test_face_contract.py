import json
from pathlib import Path

import dify_plugin  # noqa: F401 - patch before HTTP imports
import pytest
import requests
import yaml
from dify_plugin.config.config import DifyPluginEnv
from dify_plugin.core.plugin_registration import PluginRegistration
from dify_plugin.entities.tool import ToolRuntime

from tools.client import AceMediaClient, AceMediaError

IMAGE = "https://example.test/fixture.png"
TARGET = "https://example.test/target.png"
TOKEN = "fixture-only-key"


def fixture_response(body, status=200):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    response.close = lambda: None
    return response


def tool_instance():
    registration = PluginRegistration(DifyPluginEnv())
    cls = registration.get_tool_cls("ace_media", "face_transform")
    return cls(
        runtime=ToolRuntime(
            credentials={"acedata_bearer_token": TOKEN}, user_id=None, session_id=None
        ),
        session=None,
    )


@pytest.mark.parametrize(
    ("action", "path", "parameters", "expected"),
    [
        (
            "keypoints",
            "/face/analyze",
            {"image_url": IMAGE, "mode": 1, "face_model_version": 2},
            {"image_url": IMAGE, "mode": 1, "face_model_version": "2.0"},
        ),
        (
            "beautify",
            "/face/beautify",
            {"image_url": IMAGE, "smoothing": 5},
            {"image_url": IMAGE, "smoothing": 5},
        ),
        (
            "age",
            "/face/change-age",
            {"image_url": IMAGE, "age_infos": '[{"age": 20}]'},
            {"image_url": IMAGE, "age_infos": [{"age": 20}]},
        ),
        (
            "gender",
            "/face/change-gender",
            {"image_url": IMAGE, "gender_infos": '[{"gender": 0}]'},
            {"image_url": IMAGE, "gender_infos": [{"gender": 0}]},
        ),
        (
            "swap",
            "/face/swap",
            {"source_image_url": IMAGE, "target_image_url": TARGET},
            {"source_image_url": IMAGE, "target_image_url": TARGET, "async": True},
        ),
        (
            "swap",
            "/face/swap",
            {"source_image_url": IMAGE, "target_image_url": TARGET, "async": False},
            {"source_image_url": IMAGE, "target_image_url": TARGET, "async": False},
        ),
        ("cartoon", "/face/cartoon", {"image_url": IMAGE}, {"image_url": IMAGE}),
        (
            "liveness",
            "/face/detect-live",
            {"image_url": IMAGE, "face_model_version": "3.0"},
            {"image_url": IMAGE, "face_model_version": "3.0"},
        ),
    ],
)
def test_native_face_tool_sends_correct_action_payload(
    monkeypatch, action, path, parameters, expected
):
    calls = []

    def send(method, url, **kwargs):
        calls.append((method, url, kwargs))
        if expected.get("async"):
            return fixture_response({"task_id": "original-fixture-task"})
        return fixture_response({"success": True, "data": {"fixture": True}})

    monkeypatch.setattr(requests, "request", send)
    messages = list(tool_instance()._invoke({"action": action, **parameters}))
    assert len(calls) == 1
    method, url, options = calls[0]
    assert (method, url) == ("POST", "https://api.acedata.cloud" + path)
    assert options["json"] == expected
    assert options["headers"]["Authorization"] == f"Bearer {TOKEN}"
    assert options["allow_redirects"] is False
    variables = {
        m.message.variable_name: m.message.variable_value
        for m in messages
        if m.type.value == "variable"
    }
    assert variables["status"] == ("pending" if expected.get("async") else "succeeded")
    if expected.get("async"):
        assert variables["task_id"] == "original-fixture-task"


@pytest.mark.parametrize("old_version", [3, 3.0, "3"])
def test_legacy_saved_liveness_scalars_keep_the_supported_version(old_version):
    result = AceMediaClient(TOKEN).prepare(
        "face_transform",
        {"action": "liveness", "image_url": IMAGE, "face_model_version": old_version},
    )
    assert result[:3] == (
        "POST",
        "/face/detect-live",
        {"image_url": IMAGE, "face_model_version": "3.0"},
    )


def test_native_face_published_fields_match_the_wire_contract():
    definition = yaml.safe_load(Path("tools/face_generate.yaml").read_text())
    parameters = {param["name"]: param for param in definition["parameters"]}
    assert definition["identity"]["name"] == "face_transform"
    assert parameters["face_model_version"]["type"] == "string"
    assert parameters["async"]["type"] == "boolean"
    assert parameters["async"]["default"] is True


def test_face_rejects_bad_liveness_version_before_network(monkeypatch):
    monkeypatch.setattr(
        requests, "request", lambda *a, **k: pytest.fail("invalid Face request escaped")
    )
    with pytest.raises(ValueError, match="face_model_version"):
        list(
            tool_instance()._invoke(
                {"action": "liveness", "image_url": IMAGE, "face_model_version": "2.0"}
            )
        )


def test_face_access_error_does_not_retry_or_display_raw_response(monkeypatch):
    calls = []

    def reject(method, url, **kwargs):
        calls.append((method, url, kwargs))
        return fixture_response({"error": "fixture-private-error"}, 403)

    monkeypatch.setattr(requests, "request", reject)
    with pytest.raises(AceMediaError, match="HTTP 403") as error:
        list(
            tool_instance()._invoke(
                {"action": "liveness", "image_url": IMAGE, "face_model_version": "3.0"}
            )
        )
    assert len(calls) == 1 and calls[0][1].endswith("/face/detect-live")
    assert "fixture-private-error" not in str(error.value)
