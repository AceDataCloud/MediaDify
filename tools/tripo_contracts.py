import json
import re
from urllib.parse import urlsplit
from uuid import UUID

MODELS = (
    "v3.1-20260211",
    "v3.0-20250812",
    "v2.5-20250123",
    "P1-20260311",
    "P2-20260801",
)
FORMATS = {"GLB", "STL", "OBJ", "FBX", "USDZ", "3MF"}
LOOKUP_TYPES = {"id", "trace_id"}


def required_text(value: object, max_length: int, field: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"Enter {field} as text.")
    value = value.strip()
    if not value or len(value) > max_length:
        raise ValueError(f"Enter {field} with 1 to {max_length} characters.")
    return value


def https_url(value: object) -> str:
    url = required_text(value, 8192, "a public HTTPS URL")
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        raise ValueError("Enter a valid public HTTPS URL.") from None
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or port == 0
        or "\\" in parsed.netloc
        or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in url)
    ):
        raise ValueError("Enter a valid public HTTPS URL without embedded credentials.")
    return url


def task_reference(value: object, lookup: str) -> str:
    if lookup not in LOOKUP_TYPES:
        raise ValueError("Choose a task ID or trace ID lookup.")
    if lookup == "trace_id":
        return required_text(value, 256, "the original trace ID")
    text = required_text(value, 36, "the original task ID")
    try:
        return str(UUID(text))
    except ValueError:
        raise ValueError("Enter the original task ID as a UUID.") from None


def json_array(value: object, minimum: int, maximum: int, field: str) -> list:
    text = required_text(value, 4 * 8192 + 4096, field)
    try:
        items = json.loads(text)
    except (ValueError, RecursionError):
        raise ValueError(f"Enter {field} as a JSON array.") from None
    if not isinstance(items, list) or not minimum <= len(items) <= maximum:
        raise ValueError(f"Provide {minimum} to {maximum} entries for {field}.")
    return items


def generation_input(mode: str, value: object) -> dict:
    if mode == "prompt":
        return {"prompt": required_text(value, 1024, "your model prompt")}
    if mode == "image":
        return {"image_url": https_url(value)}
    if mode == "views":
        views = [
            None if item is None else https_url(item)
            for item in json_array(value, 2, 4, "reference views")
        ]
        if not views[0] or sum(item is not None for item in views) < 2:
            raise ValueError("Provide a front image and at least one other view.")
        return {"image_urls": views}
    raise ValueError("Choose prompt, image or multiple views for generation.")


def normalize_assets(data: object) -> tuple[list[dict], list[dict]]:
    if not isinstance(data, list) or not data:
        raise ValueError("The completed original task did not return recognizable results.")
    models, rig_checks = [], []
    for item in data:
        if not isinstance(item, dict):
            raise TypeError("The original task returned an invalid result item.")
        asset_id = task_reference(item.get("id"), "id")
        if isinstance(item.get("riggable"), bool):
            result = {"id": asset_id, "riggable": item["riggable"]}
            if isinstance(item.get("rig_type"), str):
                result["rig_type"] = item["rig_type"]
            rig_checks.append(result)
            continue
        file_format = item.get("format")
        if not isinstance(file_format, str) or file_format not in FORMATS:
            raise ValueError("The original task returned an unsupported model format.")
        model = {
            "id": asset_id,
            "format": file_format,
            "model_url": https_url(item.get("model_url")),
        }
        if item.get("image_url"):
            model["image_url"] = https_url(item["image_url"])
        if item.get("container") == "ZIP":
            model["container"] = "ZIP"
        models.append(model)
    return models, rig_checks


def normalize_task(value: dict | None, key: str, expected: str) -> dict:
    result = {
        "status": "unresolved",
        "reference": expected,
        "task_id": "",
        "trace_id": "",
        "model_url": "",
        "preview_url": "",
        "format": "",
        "error_code": "",
        "assets": [],
        "rig_checks": [],
    }
    if value is None or value == {}:
        return result
    if not isinstance(value, dict):
        raise TypeError("The original task returned an invalid response.")
    original_id = task_reference(value.get("id"), "id")
    trace = task_reference(value.get("trace_id"), "trace_id")
    if (original_id if key == "id" else trace) != expected:
        raise ValueError("The response did not match the requested original task.")
    result.update(status="pending", task_id=original_id, trace_id=trace)
    response = value.get("response")
    if response is None or response == {}:
        return result
    if not isinstance(response, dict) or type(response.get("success")) is not bool:
        raise ValueError("The original task returned an invalid terminal result.")
    if (
        task_reference(response.get("task_id"), "id") != original_id
        or response.get("trace_id") != trace
    ):
        raise ValueError("The terminal result did not match the requested original task.")
    if response["success"] is False:
        error = response.get("error")
        code = error.get("code") if isinstance(error, dict) else None
        code = (
            code
            if isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,120}", code)
            else "task_failed"
        )
        result.update(status="failed", error_code=code)
        return result
    assets, rig_checks = normalize_assets(response.get("data"))
    result.update(status="completed", assets=assets, rig_checks=rig_checks)
    if assets:
        first = assets[0]
        result.update(
            model_url=first["model_url"],
            preview_url=first.get("image_url", ""),
            format=first["format"],
        )
    return result
