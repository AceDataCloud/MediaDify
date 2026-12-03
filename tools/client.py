"""Shared Ace media transport and task handling, preserving the published service contracts."""

from __future__ import annotations

import json
import math
import re
import time
from typing import Any
from urllib.parse import quote, urlsplit

import requests
from jsonschema import Draft202012Validator

from tools.api_contracts import ENDPOINTS, TASK_PATHS

BASE = "https://api.acedata.cloud"
FAILED = {"failed", "error", "cancelled", "canceled", "rejected"}
COMPLETE = {"complete", "completed", "succeeded", "succeed", "success", "finished"}
SENSITIVE_KEYS = {
    "request",
    "request_body",
    "user_id",
    "actor_user_id",
    "credential_id",
    "authorization_id",
    "application_id",
    "api_key",
    "access_token",
    "refresh_token",
    "authorization",
    "headers",
    "supplier",
    "supplier_id",
    "provider_route",
    "upstream",
    "upstream_model",
    "actual_model",
    "secret",
}
MEDIA_KEYS = {"image_url", "audio_url", "video_url", "file_url", "raw_image_url", "url"}


class AceMediaError(RuntimeError):
    """A public error which never includes raw service payloads or credentials."""


def clean_result(value: Any) -> Any:
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key.lower() in SENSITIVE_KEYS or re.search(
                r"(^internal(?:_|$)|supplier|upstream|(?:^|_)secret(?:_|$))", key, re.I
            ):
                continue
            if key == "error" and item:
                result[key] = {
                    "code": item.get("code", "api_error")
                    if isinstance(item, dict)
                    else "api_error",
                    "message": "Operation failed; use the task or trace ID to inspect the request.",
                }
            else:
                result[key] = clean_result(item)
        return result
    if isinstance(value, list):
        return [clean_result(v) for v in value]
    return value


def media_urls(value: Any, *, prefer_audio: bool = False, allowed_keys=None) -> list[str]:
    result: list[str] = []
    audio_result: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, item in node.items():
                if (
                    key in (MEDIA_KEYS if allowed_keys is None else allowed_keys)
                    and isinstance(item, str)
                    and item.startswith(("https://", "http://"))
                ):
                    result.append(item)
                    if key == "audio_url":
                        audio_result.append(item)
                elif isinstance(item, (dict, list)):
                    walk(item)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(value)
    return list(dict.fromkeys(audio_result if prefer_audio and audio_result else result))


def parse_json(value: Any, name: str, *, lines: bool = False) -> Any:
    if not isinstance(value, str):
        return value
    value = value.strip()
    try:
        return json.loads(value)
    except ValueError:
        if lines:
            return [x.strip() for x in value.splitlines() if x.strip()]
        raise ValueError(f"{name} must contain valid JSON.") from None


def coerce(value: Any, name: str, schema: dict[str, Any]) -> Any:
    typ = schema.get("type")
    options = schema.get("oneOf", schema.get("anyOf", []))
    types = {s.get("type") for s in options if isinstance(s.get("type"), str)}
    if isinstance(typ, list):
        types.update(typ)
    if isinstance(typ, str) and typ in {"array", "object"}:
        value = parse_json(
            value, name, lines=typ == "array" and schema.get("items", {}).get("type") == "string"
        )
    elif (
        isinstance(value, str)
        and value.strip().startswith(("[", "{"))
        and types.intersection({"array", "object"})
    ):
        value = parse_json(value, name)
    if isinstance(typ, str) and typ in {"number", "integer"} and not isinstance(value, bool):
        if isinstance(value, str):
            try:
                value = float(value)
            except ValueError:
                raise ValueError(f"{name} must be a number.") from None
        if isinstance(value, (int, float)) and not math.isfinite(value):
            raise ValueError(f"{name} must be finite.")
        if typ == "integer" and isinstance(value, (int, float)) and value == int(value):
            value = int(value)
    if (
        isinstance(value, str)
        and types.intersection({"integer", "number"})
        and value.lstrip("-+").replace(".", "", 1).isdigit()
    ):
        number = float(value)
        value = int(number) if number.is_integer() else number
    if (
        (typ == "boolean" or types == {"boolean"})
        and isinstance(value, str)
        and value.lower() in {"true", "false"}
    ):
        value = value.lower() == "true"
    return value


def validate(value: Any, schema: dict[str, Any], context: str) -> None:
    errors = list(Draft202012Validator(schema).iter_errors(value))
    if errors:
        first = errors[0]
        location = ".".join(str(x) for x in first.absolute_path) or context
        raise ValueError(
            f"Invalid {location}: does not meet the API's {first.validator} constraint."
        )


def allows_property(schema: dict[str, Any], name: str, values: dict[str, Any]) -> bool:
    if name in schema.get("properties", {}):
        return True
    for group in ["oneOf", "anyOf", "allOf"]:
        for branch in schema.get(group, []):
            discriminators = {
                k: v
                for k, v in branch.get("properties", {}).items()
                if k in {"action", "mode"} and (v.get("enum") or "const" in v)
            }
            matches = all(
                k not in values or values[k] in v.get("enum", [v.get("const")])
                for k, v in discriminators.items()
            )
            if matches and allows_property(branch, name, values):
                return True
    return False


class AceMediaClient:
    def __init__(self, bearer_token: str) -> None:
        if not isinstance(bearer_token, str) or not bearer_token.strip():
            raise ValueError("An Ace Data Cloud token is required.")
        token = bearer_token.strip()
        self._token = token[7:].strip() if token.lower().startswith("bearer ") else token
        if not self._token:
            raise ValueError("An Ace Data Cloud token is required.")

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        *,
        read_only: bool = False,
        validation: bool = False,
    ) -> dict[str, Any] | list[Any]:
        attempts = 3 if read_only else 1
        for attempt in range(attempts):
            try:
                with requests.request(
                    method,
                    BASE + path,
                    json=payload,
                    params=query,
                    headers={
                        "Authorization": "Bearer " + self._token,
                        "Accept": "application/json",
                        **(headers or {}),
                    },
                    timeout=(10, 60),
                    allow_redirects=False,
                ) as response:
                    if not 200 <= response.status_code < 300:
                        raise AceMediaError(
                            f"Ace Data Cloud HTTP {response.status_code}. Check service access and request history before submitting again."
                        )
                    if response.status_code == 204:
                        return {}
                    body = response.json()
                    trace = response.headers.get("x-trace-id")
                    if isinstance(body, dict) and trace and not body.get("trace_id"):
                        body["trace_id"] = trace
                break
            except requests.RequestException as exc:
                if attempt + 1 < attempts:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise AceMediaError(
                    f"Connection failed ({type(exc).__name__}). Preserve any accepted task ID and inspect request history before resubmitting."
                ) from None
            except ValueError:
                raise AceMediaError("The service returned invalid JSON.") from None
        if body is None and (validation or path in TASK_PATHS):
            return {}
        if not isinstance(body, (dict, list)):
            raise AceMediaError("The service returned an invalid result.")
        if (
            not validation
            and isinstance(body, dict)
            and (body.get("success") is False or body.get("error"))
        ):
            raise AceMediaError(
                "The service reported an error. Inspect the request using its task or trace ID."
            )
        return body

    def validate(self) -> None:
        body = self._request("GET", "/v1/models", read_only=True, validation=True)
        if not isinstance(body, dict) or not isinstance(body.get("data"), list) or not body["data"]:
            raise AceMediaError("The application key could not read the model catalog.")

    def prepare(
        self, tool: str, parameters: dict[str, Any]
    ) -> tuple[str, str, dict[str, Any], dict[str, Any], dict[str, str], bool, bool]:
        endpoint = ENDPOINTS[tool]
        params = {k: v for k, v in parameters.items() if v is not None}
        if endpoint.get("selector"):
            choice = params.get("action", endpoint["selector_default"])
            if choice not in endpoint["selector"]:
                raise ValueError("Unsupported operation.")
            endpoint = ENDPOINTS[endpoint["selector"][choice]]
        params = adapt_parameters(tool, params, endpoint)
        values = {**endpoint.get("defaults", {}), **params, **endpoint.get("fixed", {})}
        properties = endpoint["properties"]
        body: dict[str, Any] = {}
        for name, schema in properties.items():
            if name in values and values[name] != "":
                body[name] = coerce(values[name], name, schema)
            elif name in values and name in endpoint.get("allow_empty", []):
                body[name] = values[name]
        query_action = values.get("action") in endpoint.get("query_actions", [])
        if (
            not query_action
            and "async" in properties
            and allows_property(endpoint["schema"], "async", values)
        ):
            body["async"] = body.get("async", True) if tool == "face_transform" else True
        if "stream" in properties and allows_property(endpoint["schema"], "stream", values):
            body["stream"] = False
        if "response_format" in properties and endpoint.get("media_response"):
            body["response_format"] = "url"
        path = endpoint["path"]
        query: dict[str, Any] = {}
        request_headers: dict[str, str] = {}
        for parameter in endpoint.get("parameters", []):
            name = parameter["name"]
            input_name = "idempotency_key" if name.lower() == "idempotency-key" else name
            if input_name not in values or values[input_name] == "":
                if parameter.get("required"):
                    raise ValueError(f"{input_name} is required.")
                continue
            value = coerce(values[input_name], input_name, parameter.get("schema", {}))
            validate(value, parameter.get("schema", {}), input_name)
            if parameter["in"] == "path":
                path = path.replace("{" + name + "}", quote(str(value), safe=""))
            elif parameter["in"] == "query":
                query[name] = value
            elif parameter["in"] == "header":
                request_headers[name] = str(value)
        body = finalize_payload(tool, body, values, endpoint)
        validate(body, endpoint["schema"], "parameters")
        action = body.get("action")
        if endpoint.get("destructive") or action in {"delete", "archive"}:
            if params.get("confirm") is not True:
                raise ValueError(
                    "Set confirm to true to perform this deletion or archive operation."
                )
        read_only = (
            endpoint["method"] == "GET"
            or endpoint.get("read_only", False)
            or (endpoint.get("query_actions") and action in endpoint["query_actions"])
        )
        asynchronous = endpoint.get("asynchronous", False) or body.get("async") is True
        return (
            endpoint["method"],
            path,
            body,
            query,
            request_headers,
            bool(read_only),
            bool(asynchronous),
        )

    def invoke(self, tool: str, parameters: dict[str, Any]) -> dict[str, Any]:
        endpoint = ENDPOINTS[tool]
        if endpoint.get("operation") == "task":
            task_id = parameters.get("task_id") or parameters.get("id")
            trace_id = parameters.get("trace_id") if "trace_id" in endpoint["properties"] else None
            if not (isinstance(task_id, str) and task_id.strip()) and not (
                isinstance(trace_id, str) and trace_id.strip()
            ):
                raise ValueError("A task ID or supported trace ID is required.")
            lookup = {"action": "retrieve"}
            if task_id:
                lookup["id"] = task_id
            if trace_id:
                lookup["trace_id"] = trace_id
            wait = coerce(parameters.get("wait_seconds", 0), "wait_seconds", {"type": "integer"})
            validate(wait, {"type": "integer", "minimum": 0, "maximum": 240}, "wait_seconds")
            deadline = time.monotonic() + wait
            while True:
                body = self._request("POST", endpoint["task_path"], lookup, read_only=True)
                resolved_id = str(
                    task_id or (body.get("id") if isinstance(body, dict) else "") or ""
                )
                result = self.normalize(
                    body,
                    resolved_id,
                    retrieved=True,
                    prefer_audio=endpoint.get("prefer_audio", False),
                    allowed_media_keys=endpoint.get("result_media_keys"),
                    extra_complete_states=endpoint.get("extra_complete_states", []),
                    task_record_status_authoritative=endpoint.get(
                        "task_record_status_authoritative", False
                    ),
                )
                if result["status"] != "pending" or time.monotonic() >= deadline:
                    return result
                time.sleep(min(5, max(0, deadline - time.monotonic())))
        method, path, body, query, headers, read_only, asynchronous = self.prepare(tool, parameters)
        result = self._request(
            method,
            path,
            body if method not in {"GET", "DELETE"} else None,
            query,
            headers,
            read_only=read_only,
        )
        if endpoint.get("operation") == "batch":
            items = (
                result
                if isinstance(result, list)
                else result.get("items", result.get("tasks", result.get("data", [])))
            )
            if not isinstance(items, list):
                items = []
            normalized = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                try:
                    normalized.append(
                        self.normalize(
                            item,
                            str(item.get("id") or item.get("task_id") or ""),
                            retrieved=True,
                            prefer_audio=endpoint.get("prefer_audio", False),
                            allowed_media_keys=endpoint.get("result_media_keys"),
                            extra_complete_states=endpoint.get("extra_complete_states", []),
                            task_record_status_authoritative=endpoint.get(
                                "task_record_status_authoritative", False
                            ),
                        )
                    )
                except AceMediaError:
                    normalized.append(
                        {
                            "status": "failed",
                            "success": False,
                            "task_id": str(item.get("id") or item.get("task_id") or ""),
                            "trace_id": "",
                            "media_urls": [],
                            "data": {},
                            "result": {},
                        }
                    )
            status = (
                "pending"
                if any(x["status"] == "pending" for x in normalized)
                else "failed"
                if any(x["status"] == "failed" for x in normalized)
                else "succeeded"
            )
            return {
                "status": status,
                "success": status == "succeeded",
                "task_id": "",
                "trace_id": "",
                "media_urls": [u for x in normalized for u in x["media_urls"]],
                "data": normalized,
                "result": {"items": normalized},
            }
        task_id = (
            str(
                result.get("task_id")
                or (
                    result.get("task", {}).get("id") if isinstance(result.get("task"), dict) else ""
                )
                or ""
            )
            if isinstance(result, dict)
            else ""
        )
        return self.normalize(
            result,
            task_id,
            synchronous=not asynchronous,
            prefer_audio=endpoint.get("prefer_audio", False),
            allowed_media_keys=endpoint.get("result_media_keys"),
            extra_complete_states=endpoint.get("extra_complete_states", []),
            task_record_status_authoritative=endpoint.get(
                "task_record_status_authoritative", False
            ),
        )

    def normalize(
        self,
        body: dict[str, Any] | list[Any],
        task_id: str,
        *,
        retrieved: bool = False,
        synchronous: bool = False,
        prefer_audio: bool = False,
        allowed_media_keys=None,
        extra_complete_states=(),
        task_record_status_authoritative=False,
    ) -> dict[str, Any]:
        pending = {
            "status": "pending",
            "success": False,
            "task_id": task_id,
            "trace_id": "",
            "media_urls": [],
            "data": {},
            "result": {},
        }
        unfinished = (
            retrieved
            and isinstance(body, dict)
            and "finished_at" in body
            and body["finished_at"] is None
        )
        if retrieved and isinstance(body, dict) and "response" in body:
            result = body.get("response")
        else:
            result = body
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except ValueError:
                result = {}
        if result is None or result == {} and retrieved:
            return pending
        states = []
        errors = []

        def visit(node: Any) -> None:
            if isinstance(node, dict):
                if node.get("success") is False or node.get("error"):
                    errors.append(True)
                for key, value in node.items():
                    if key in {"state", "status"} and isinstance(value, str):
                        states.append(value.lower())
                    elif key in {"data", "content", "task"}:
                        visit(value)
            elif isinstance(node, list):
                for item in node:
                    visit(item)

        if not (synchronous and not task_id):
            visit(result)
        if (
            task_record_status_authoritative
            and retrieved
            and isinstance(body, dict)
            and isinstance(body.get("status"), str)
        ):
            states = [body["status"].lower()]
        urls = media_urls(
            clean_result(result), prefer_audio=prefer_audio, allowed_keys=allowed_media_keys
        )
        complete = COMPLETE | set(extra_complete_states)
        failures = errors or any(s in FAILED for s in states)
        if failures and not unfinished and not (urls and False):
            raise AceMediaError(
                "Task failed. Use its task or trace ID to inspect the service request."
            )
        done = (
            (synchronous and not task_id)
            or (bool(states) and all(s in complete for s in states))
            or (bool(urls) and not states)
        )
        if failures and urls and False:
            done = all(s in complete | FAILED for s in states)
        if (
            retrieved
            and isinstance(body, dict)
            and body.get("finished_at")
            and not states
            and result
        ):
            done = True
        if unfinished:
            done = False
        if not done and not task_id:
            raise AceMediaError(
                "No task ID or completed result was returned. Check request history before submitting again."
            )
        status = "partial" if done and failures else "succeeded" if done else "pending"
        data = (
            result.get("data", result.get("content", result))
            if isinstance(result, dict)
            else result
        )
        trace = (
            str(
                result.get("trace_id")
                or (body.get("trace_id") if isinstance(body, dict) else "")
                or ""
            )
            if isinstance(result, dict)
            else ""
        )
        return {
            "status": status,
            "success": status == "succeeded",
            "task_id": task_id,
            "trace_id": trace,
            "media_urls": urls if done else [],
            "data": clean_result(data),
            "result": clean_result(result if isinstance(result, dict) else {"items": result}),
        }


def adapt_parameters_face(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if "face_model_version" not in endpoint["properties"]:
        return params
    version = params.get("face_model_version")
    if type(version) is int:
        params["face_model_version"] = f"{version}.0"
    elif type(version) is float and math.isfinite(version):
        params["face_model_version"] = str(version)
    elif isinstance(version, str) and version.strip() in {"2", "3"}:
        params["face_model_version"] = f"{version.strip()}.0"
    return params


def adapt_parameters_fish(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["method"] == "GET" and endpoint["path"] == "/fish/model":
        if "query" in params:
            params["title"] = params.pop("query")
        if "limit" in params:
            params["page_size"] = params.pop("limit")
    return params


def adapt_parameters_gpt_image(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if "count" in params:
        params["n"] = params.pop("count")
    if "image_urls" in params:
        images = params.pop("image_urls")
        if isinstance(images, str) and not images.startswith("data:"):
            images = parse_json(images, "image_urls", lines=True)
        params["image"] = images
    return params


def adapt_parameters_happyhorse(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"].endswith("/videos") and not params.get("model"):
        params["model"] = {
            "generate": "happyhorse-1.1-t2v",
            "image_to_video": "happyhorse-1.1-i2v",
            "reference_to_video": "happyhorse-1.1-r2v",
            "video_edit": "happyhorse-1.0-video-edit",
        }[params.get("action", "generate")]
    return params


def adapt_parameters_producer(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"] == "/producer/audios":
        params.setdefault("lyric", "")
        params.setdefault("prompt", "")
    return params


def adapt_parameters_seedance(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if not endpoint["path"].endswith("/videos"):
        return params
    if "camera_fixed" in params:
        params["camerafixed"] = params.pop("camera_fixed")
    if "image_url" in params and "first_frame_url" not in params:
        params["first_frame_url"] = params.pop("image_url")
    helpers = [
        "prompt",
        "first_frame_url",
        "last_frame_url",
        "reference_image_urls",
        "reference_audio_urls",
        "reference_video_urls",
    ]
    if params.get("content"):
        if any(params.get(k) for k in helpers):
            raise ValueError("Use content JSON or the prompt/reference shortcuts, not both.")
    else:
        content = []
        if params.get("prompt"):
            content.append({"type": "text", "text": params["prompt"]})
        for name, role in [("first_frame_url", "first_frame"), ("last_frame_url", "last_frame")]:
            if params.get(name):
                content.append(
                    {"type": "image_url", "role": role, "image_url": {"url": params[name]}}
                )
        for name, typ, role in [
            ("reference_image_urls", "image_url", "reference_image"),
            ("reference_audio_urls", "audio_url", "reference_audio"),
            ("reference_video_urls", "video_url", "reference_video"),
        ]:
            if params.get(name):
                urls = parse_json(params[name], name, lines=True)
                if not isinstance(urls, list):
                    raise ValueError(name + " must be an array.")
                content.extend({"type": typ, "role": role, typ: {"url": url}} for url in urls)
        if not content:
            raise ValueError("A prompt or reference content is required.")
        params["content"] = content
    if params.get("frames") is not None and params.get("duration") is not None:
        raise ValueError("Use frames or duration, not both.")
    return params


def adapt_parameters_seedream(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if "image_urls" in params and "image" not in params:
        params["image"] = parse_json(params.pop("image_urls"), "image_urls", lines=True)
    if params.get("max_images") is not None:
        params["sequential_image_generation_options"] = {"max_images": params.pop("max_images")}
    if params.get("optimize_prompt_mode"):
        params["optimize_prompt_options"] = {"mode": params.pop("optimize_prompt_mode")}
    if params.pop("web_search", False):
        params["tools"] = [{"type": "web_search"}]
    return params


def adapt_parameters_suno(
    tool: str, params: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"] == "/suno/audios" and isinstance(params.get("audio_urls"), str):
        params["audio_urls"] = parse_json(params["audio_urls"], "audio_urls", lines=True)
    return params


def adapt_parameters(tool: str, params: dict[str, Any], endpoint: dict[str, Any]) -> dict[str, Any]:
    if endpoint["service"] == "minimax":
        return adapt_parameters_minimax(tool, params)
    if endpoint["service"] == "face":
        return adapt_parameters_face(tool, params, endpoint)
    if endpoint["service"] == "fish":
        return adapt_parameters_fish(tool, params, endpoint)
    if endpoint["service"] == "gpt_image":
        return adapt_parameters_gpt_image(tool, params, endpoint)
    if endpoint["service"] == "happyhorse":
        return adapt_parameters_happyhorse(tool, params, endpoint)
    if endpoint["service"] == "producer":
        return adapt_parameters_producer(tool, params, endpoint)
    if endpoint["service"] == "seedance":
        return adapt_parameters_seedance(tool, params, endpoint)
    if endpoint["service"] == "seedream":
        return adapt_parameters_seedream(tool, params, endpoint)
    if endpoint["service"] == "suno":
        return adapt_parameters_suno(tool, params, endpoint)
    return params


def adapt_parameters_minimax(tool: str, params: dict[str, Any]) -> dict[str, Any]:
    if tool == "minimax_list_tasks":
        if params.get("action") not in (None, "", "retrieve_batch"):
            raise ValueError(
                "List Tasks only lists tasks; use the retrieve or delete tool instead."
            )
        if params.get("id") not in (None, ""):
            raise ValueError("Use the retrieve tool to query one task ID.")
    if tool == "minimax_delete_task":
        if params.get("action") not in (None, "", "delete"):
            raise ValueError("Delete Task only deletes one task.")
        task_id = params.get("id")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("A single task ID is required for deletion.")
        if any(
            params.get(name) not in (None, "", [])
            for name in ("ids", "limit", "offset", "created_at_min", "created_at_max")
        ):
            raise ValueError("Delete Task accepts one task ID, not a batch or list filters.")
        params = {**params, "id": task_id.strip()}
    return params


def finalize_payload_flux(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"].endswith("/images"):
        if endpoint["operation"] == "edit":
            if not body.get("image_url"):
                raise ValueError("Editing requires a reference image.")
            if body.get("model") not in ["flux-kontext-pro", "flux-kontext-max"]:
                raise ValueError("Image editing requires a Kontext model.")
        if str(body.get("model", "")).startswith("flux-kontext") and body.get("size") not in [
            "21:9",
            "16:9",
            "4:3",
            "3:2",
            "1:1",
            "2:3",
            "3:4",
            "9:16",
            "9:21",
        ]:
            raise ValueError("Kontext size must be an aspect ratio such as 1:1.")
    return body


def finalize_payload_gpt_image(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["operation"] == "edit" and not body.get("image"):
        raise ValueError("Reference images are required for editing.")
    if endpoint["operation"] not in {"generate", "edit"}:
        return body

    model_value = body.get("model")
    model = model_value if isinstance(model_value, str) else ""
    is_26 = bool(re.fullmatch(r"gpt-image-2\.6-(flare|sunburst)(:(reverse|official))?", model))
    is_25_or_26 = bool(
        re.fullmatch(r"gpt-image-2\.[56]-(flare|sunburst)(:(reverse|official))?", model)
    )
    if body.get("quality") in {"xhigh", "max"} and not is_25_or_26:
        raise ValueError("xhigh and max quality require a GPT Image 2.5 or 2.6 model.")
    if "complexity" in body and not is_26:
        raise ValueError("Composition complexity requires a GPT Image 2.6 model.")

    gif = body.get("output_format") == "gif"
    if gif and not is_26:
        raise ValueError("GIF output requires a GPT Image 2.6 model.")
    if gif and ("output_compression" in body or body.get("partial_images", 0) > 0):
        raise ValueError("GIF cannot be combined with output compression or partial images.")
    if any(key in body for key in ("frame_count", "frame_duration_ms")) and not gif:
        raise ValueError("GIF frame options require output_format=gif.")

    if "markup" in body:
        if not is_26 or gif or values.get("mask") or values.get("prompt_rewriter"):
            raise ValueError(
                "Markup requires a static GPT Image 2.6 edit without mask or prompt rewriter."
            )
        markup = body["markup"]
        url = markup.get("image_url") if isinstance(markup, dict) else markup
        if not isinstance(url, str):
            raise ValueError("Markup must be an HTTPS URL, PNG data URL or image_url object.")
        url = url.strip()
        if url.startswith("data:image/png;base64,"):
            valid = bool(url.removeprefix("data:image/png;base64,"))
        else:
            try:
                parsed = urlsplit(url)
                valid = (
                    parsed.scheme == "https"
                    and bool(parsed.hostname)
                    and not (parsed.username or parsed.password)
                )
            except ValueError:
                valid = False
        if not valid:
            raise ValueError("Markup must be an HTTPS URL or PNG data URL without credentials.")
        body["markup"] = {**markup, "image_url": url} if isinstance(markup, dict) else url
    return body


def finalize_payload_happyhorse(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"].endswith("/videos"):
        action = body.get("action", "generate")
        suffix = {
            "generate": "t2v",
            "image_to_video": "i2v",
            "reference_to_video": "r2v",
            "video_edit": "video-edit",
        }[action]
        if not body["model"].endswith(suffix):
            raise ValueError("Select a model matching the action.")
        required = {
            "generate": ["prompt"],
            "image_to_video": ["image_url"],
            "reference_to_video": ["prompt", "image_urls"],
            "video_edit": ["prompt", "video_url"],
        }[action]
        if any(not body.get(k) for k in required):
            raise ValueError("Missing action inputs: " + ", ".join(required))
        if action in ["image_to_video", "video_edit"]:
            body.pop("ratio", None)
        if action == "video_edit":
            body.pop("duration", None)
    return body


def finalize_payload_kling(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"] == "/kling/videos":
        action = body.get("action")
        if action == "text2video" and not body.get("prompt"):
            raise ValueError("A video prompt is required.")
        if (
            action == "image2video"
            and not body.get("start_image_url")
            and not body.get("image_list")
        ):
            raise ValueError("Image-to-video requires a first frame or image list.")
        if action == "extend" and not body.get("video_id"):
            raise ValueError("Extension requires a video ID.")
    return body


def finalize_payload_minimax(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"] == "/minimax/videos":
        if body.get("resolution") == "480P":
            raise ValueError(
                "The verified MiniMax H3 service supports 768P and 2K; choose one of those resolutions."
            )
        content = body.get("content")
        if isinstance(content, list) and not any(
            isinstance(item, dict)
            and item.get("type") == "text"
            and isinstance(item.get("text"), str)
            and item["text"].strip()
            for item in content
        ):
            raise ValueError("Content must include a non-empty text prompt.")
        if isinstance(content, list):
            roles = {
                item.get("role") or ("first_frame" if item.get("type") == "image_url" else None)
                for item in content
                if isinstance(item, dict)
            }
            has_frame = bool(roles & {"first_frame", "last_frame"})
            has_reference = bool(roles & {"reference_image", "reference_video", "reference_audio"})
            if has_frame and has_reference:
                raise ValueError("Frame images cannot be mixed with reference media.")
            if not has_frame and not has_reference and body.get("ratio") in (None, "adaptive"):
                raise ValueError("Text-to-video requires a non-adaptive aspect ratio.")
    return body


def finalize_payload_nano_banana(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"].endswith("/images"):
        if endpoint["operation"] == "edit" and not body.get("image_urls"):
            raise ValueError("Reference images are required for editing.")
    return body


def finalize_payload_producer(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"] == "/producer/audios":
        action = body.get("action", "generate")
        if action != "generate" and not body.get("audio_id"):
            raise ValueError("The selected action requires an existing audio ID.")
    return body


def finalize_payload_seedance(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"].endswith("/videos") and body.get("frames") is not None:
        body.pop("duration", None)
    return body


def finalize_payload_seedream(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"].endswith("/images"):
        operation = endpoint["operation"]
        if operation in ["edit", "decompose"] and not body.get("image"):
            raise ValueError("A reference image is required.")
        if operation != "decompose" and not body.get("prompt"):
            raise ValueError("A prompt is required.")
        # Dify waits for task results. Seedream defaults to non-streaming and some
        # models reject even an explicit false stream field.
        body.pop("stream", None)
        if body.get("model") == "doubao-seedream-5-0-pro-260628":
            images = body.get("image", [])
            images = images if isinstance(images, list) else [images]
            if len(images) > 10:
                raise ValueError("Seedream 5.0 Pro accepts at most 10 reference images.")
            if body.get("sequential_image_generation") == "auto" or body.get("tools"):
                raise ValueError(
                    "Sequential generation and web search require a supporting Lite model."
                )
        if body.get("layer_decomposition") and body.get("background"):
            raise ValueError("Layer decomposition and background control cannot be combined.")
        if body.get("background") == "transparent":
            body["output_format"] = "png"
    return body


def finalize_payload_suno(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["path"] == "/suno/audios":
        action = body.get("action", "generate")
        if action == "generate":
            if body.get("custom"):
                if (
                    not body.get("instrumental")
                    and not body.get("lyric")
                    and not body.get("lyric_prompt")
                ):
                    raise ValueError("Custom vocal music requires lyrics or a lyric prompt.")
            elif not body.get("prompt"):
                raise ValueError("A music description is required.")
        required = {
            "extend": ["audio_id", "continue_at"],
            "cover": ["audio_id"],
            "concat": ["audio_id"],
            "artist_consistency": ["persona_id"],
            "artist_consistency_vox": ["persona_id"],
            "remaster": ["audio_id"],
            "stems": ["audio_id"],
            "all_stems": ["audio_id"],
            "replace_section": ["audio_id", "replace_section_start", "replace_section_end"],
            "upload_extend": ["audio_id", "continue_at"],
            "upload_cover": ["audio_id"],
            "mashup": ["mashup_audio_ids"],
            "underpainting": ["audio_id", "underpainting_start", "underpainting_end"],
            "overpainting": ["audio_id", "overpainting_start", "overpainting_end"],
            "samples": ["audio_id", "samples_start", "samples_end"],
            "adjust_speed": ["audio_id", "speed_multiplier"],
            "add_stem": ["audio_id"],
            "extract_stem": ["audio_id"],
            "sounds": ["sound"],
        }.get(action, [])
        if any(body.get(k) is None or body.get(k) == "" for k in required):
            raise ValueError(
                "The selected action is missing required inputs: " + ", ".join(required)
            )
        for start, end in [
            ("replace_section_start", "replace_section_end"),
            ("underpainting_start", "underpainting_end"),
            ("overpainting_start", "overpainting_end"),
            ("samples_start", "samples_end"),
        ]:
            if start in body and end in body and body[end] <= body[start]:
                raise ValueError(end + " must exceed " + start + ".")
    return body


def finalize_payload(
    tool: str, body: dict[str, Any], values: dict[str, Any], endpoint: dict[str, Any]
) -> dict[str, Any]:
    if endpoint["service"] == "digitalhuman" and endpoint["path"] == "/digital-human/videos":
        if not (body.get("video_url") or body.get("image_url")):
            raise ValueError("Provide a source video URL or image URL.")
        if not body.get("audio_url") and not (body.get("text") and body.get("voice_id")):
            raise ValueError("Provide driving audio, or text together with an owned voice ID.")
    if endpoint["service"] == "gemini" and endpoint["path"] == "/gemini/videos":
        for field in ("image_urls", "video_urls"):
            if isinstance(body.get(field), list):
                if any(not isinstance(value, str) for value in body[field]):
                    raise ValueError("Reference URLs must be strings.")
                body[field] = [value.strip() for value in body[field] if value.strip()]
        if body.get("video_urls") and not body.get("image_urls"):
            raise ValueError("Video editing requires at least one reference image URL.")
    if endpoint["service"] == "maestro" and endpoint["path"] == "/maestro/videos":
        if body.get("action", "generate") != "generate" and not body.get("ref_task_id"):
            raise ValueError("Remix, edit and extend require the original reference task ID.")
        if body.get("scenario") in {"avatar", "captions"} and not body.get("file_urls"):
            raise ValueError("The selected scenario requires appropriate reference media URLs.")
    if endpoint["service"] == "flux":
        return finalize_payload_flux(tool, body, values, endpoint)
    if endpoint["service"] == "gpt_image":
        return finalize_payload_gpt_image(tool, body, values, endpoint)
    if endpoint["service"] == "happyhorse":
        return finalize_payload_happyhorse(tool, body, values, endpoint)
    if endpoint["service"] == "kling":
        return finalize_payload_kling(tool, body, values, endpoint)
    if endpoint["service"] == "minimax":
        return finalize_payload_minimax(tool, body, values, endpoint)
    if endpoint["service"] == "nano_banana":
        return finalize_payload_nano_banana(tool, body, values, endpoint)
    if endpoint["service"] == "producer":
        return finalize_payload_producer(tool, body, values, endpoint)
    if endpoint["service"] == "seedance":
        return finalize_payload_seedance(tool, body, values, endpoint)
    if endpoint["service"] == "seedream":
        return finalize_payload_seedream(tool, body, values, endpoint)
    if endpoint["service"] == "suno":
        return finalize_payload_suno(tool, body, values, endpoint)
    return body
