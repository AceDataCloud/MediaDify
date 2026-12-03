import json
from pathlib import Path

import dify_plugin  # noqa: F401 - load SDK before requests
import pytest
import requests
import yaml
from dify_plugin.entities.tool import ToolRuntime

from tools.api_contracts import ENDPOINTS
from tools.client import AceMediaClient as AceDataGPTImageClient
from tools.gpt_image_edit import GptImageEditTool
from tools.gpt_image_generate import GptImageGenerateTool


@pytest.mark.parametrize("name", ["gpt_image_generate_image", "gpt_image_edit_image"])
def test_dify_forms_expose_advanced_options(name):
    filename = "gpt_image_generate.yaml" if "generate" in name else "gpt_image_edit.yaml"
    definition = yaml.safe_load((Path("tools") / filename).read_text())
    params = {item["name"]: item for item in definition["parameters"]}
    assert {"xhigh", "max"} <= {option["value"] for option in params["quality"]["options"]}
    assert "gif" in {option["value"] for option in params["output_format"]["options"]}
    assert {"complexity", "frame_count", "frame_duration_ms"} <= params.keys()
    assert ("markup" in params) is ("edit" in name)
    for field in ("quality", "output_format", "complexity", "frame_count", "frame_duration_ms"):
        assert (
            ENDPOINTS[name]["properties"][field] == ENDPOINTS[name]["schema"]["properties"][field]
        )


@pytest.mark.parametrize("tool", ["gpt_image_generate_image", "gpt_image_edit_image"])
def test_gif_parameters_reach_the_public_api(tool):
    inputs = {
        "prompt": "A short animated scene",
        "model": "gpt-image-2.6-flare:official",
        "quality": "max",
        "output_format": "gif",
        "complexity": "medium",
        "frame_count": 9,
        "frame_duration_ms": 200,
    }
    if "edit" in tool:
        inputs["image_urls"] = "https://example.test/reference.png"
    _, _, body, _, _, _, asynchronous = AceDataGPTImageClient("test-key").prepare(tool, inputs)
    assert asynchronous
    assert {
        name: body[name]
        for name in ("quality", "output_format", "complexity", "frame_count", "frame_duration_ms")
    } == {
        "quality": "max",
        "output_format": "gif",
        "complexity": "medium",
        "frame_count": 9,
        "frame_duration_ms": 200,
    }


@pytest.mark.parametrize("quality", ["xhigh", "max"])
@pytest.mark.parametrize("model", ["gpt-image-2.5-sunburst:reverse", "gpt-image-2.6-flare"])
def test_high_quality_is_preserved_for_supported_models(model, quality):
    body = AceDataGPTImageClient("test-key").prepare(
        "gpt_image_generate_image", {"prompt": "test", "model": model, "quality": quality}
    )[2]
    assert body["quality"] == quality


@pytest.mark.parametrize(
    "markup",
    [
        "https://example.test/annotation.png",
        '{"image_url":"https://example.test/annotation.png"}',
        "data:image/png;base64,aGVsbG8=",
    ],
)
def test_static_markup_is_sent_without_changing_its_identity(markup):
    body = AceDataGPTImageClient("test-key").prepare(
        "gpt_image_edit_image",
        {
            "prompt": "edit",
            "model": "gpt-image-2.6-sunburst",
            "image_urls": "https://example.test/reference.png",
            "markup": markup,
        },
    )[2]
    assert body["markup"] == (json.loads(markup) if markup.startswith("{") else markup)


@pytest.mark.parametrize(
    "extra",
    [
        {"model": "gpt-image-2", "quality": "xhigh"},
        {"model": "gpt-image-2.5-flare", "output_format": "gif"},
        {"model": "gpt-image-2.5-flare", "complexity": "high"},
        {"model": "gpt-image-2.6-flare", "frame_count": 9},
        {"model": "gpt-image-2.6-flare", "output_format": "gif", "frame_count": 1},
        {"model": "gpt-image-2.6-flare", "output_format": "gif", "frame_duration_ms": 19},
        {"model": "gpt-image-2.6-flare", "output_format": "gif", "output_compression": 80},
        {"model": "gpt-image-2.6-flare", "output_format": "gif", "partial_images": 1},
    ],
)
def test_invalid_advanced_combinations_never_submit(monkeypatch, extra):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("invalid request escaped"))
    with pytest.raises(ValueError):
        AceDataGPTImageClient("test-key").invoke(
            "gpt_image_generate_image", {"prompt": "test", **extra}
        )


@pytest.mark.parametrize(
    "extra",
    [
        {"model": "gpt-image-2", "markup": "https://example.test/annotation.png"},
        {
            "model": "gpt-image-2.6-flare",
            "output_format": "gif",
            "markup": "https://example.test/annotation.png",
        },
        {
            "model": "gpt-image-2.6-flare",
            "markup": "https://example.test/annotation.png",
            "mask": "https://example.test/mask.png",
        },
        {
            "model": "gpt-image-2.6-flare",
            "markup": "https://example.test/annotation.png",
            "prompt_rewriter": "on",
        },
        {"model": "gpt-image-2.6-flare", "markup": "file:///tmp/annotation.png"},
        {"model": "gpt-image-2.6-flare", "markup": "https://[bad-address"},
        {"model": "gpt-image-2.6-flare", "markup": "data:image/jpeg;base64,aGVsbG8="},
        {
            "model": "gpt-image-2.6-flare",
            "markup": '{"image_url":"https://example.test/a.png","extra":1}',
        },
    ],
)
def test_invalid_markup_never_submits(monkeypatch, extra):
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("invalid request escaped"))
    with pytest.raises(ValueError):
        AceDataGPTImageClient("test-key").invoke(
            "gpt_image_edit_image",
            {"prompt": "test", "image_urls": "https://example.test/a.png", **extra},
        )


@pytest.mark.parametrize("tool_class", [GptImageGenerateTool, GptImageEditTool])
def test_dify_sdk_tool_submits_the_advanced_fields_once(monkeypatch, tool_class):
    calls = []

    def request(*args, **kwargs):
        calls.append((args, kwargs))
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"task_id":"fixture-task"}'
        response.close = lambda: None
        return response

    monkeypatch.setattr(requests, "request", request)
    tool = tool_class(
        runtime=ToolRuntime(
            credentials={"acedata_bearer_token": "fixture-key"}, user_id=None, session_id=None
        ),
        session=None,
    )
    inputs = {
        "prompt": "test",
        "model": "gpt-image-2.6-flare",
        "quality": "xhigh",
        "output_format": "gif",
        "frame_count": 4,
    }
    if tool_class is GptImageEditTool:
        inputs["image_urls"] = "https://example.test/reference.png"
    messages = list(tool._invoke(inputs))
    assert len(calls) == 1 and calls[0][1]["json"]["frame_count"] == 4
    assert calls[0][1]["json"]["quality"] == "xhigh"
    variables = {
        m.message.variable_name: m.message.variable_value
        for m in messages
        if m.type.value == "variable"
    }
    assert variables["status"] == "pending" and variables["task_id"] == "fixture-task"


def test_existing_default_request_does_not_add_advanced_parameters():
    body = AceDataGPTImageClient("test-key").prepare(
        "gpt_image_generate_image", {"prompt": "test"}
    )[2]
    assert body["model"] == "gpt-image-2" and body["quality"] == "auto"
    assert not {"complexity", "frame_count", "frame_duration_ms", "markup"} & body.keys()
