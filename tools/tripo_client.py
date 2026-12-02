"""Tripo operations using the consolidated Ace transport."""

from time import monotonic, sleep

from tools.client import AceMediaClient, AceMediaError
from tools.tripo_contracts import (
    MODELS,
    generation_input,
    json_array,
    normalize_task,
    task_reference,
)


class TripoClient(AceMediaClient):
    def generate(self, mode: str, value: object, model: str, texture: str) -> str:
        if model not in MODELS or texture not in ("none", "standard"):
            raise ValueError("Choose a supported Tripo model and texture mode.")
        body = {
            "action": "generate",
            "async": True,
            "model": model,
            "texture": texture,
            **generation_input(mode, value),
        }
        payload = self._request("POST", "/tripo/generations", body)
        if not isinstance(payload, dict):
            raise AceMediaError("Tripo rejected the generation. Check the original request record.")
        return task_reference(payload.get("task_id"), "id")

    def get_task(self, lookup: str, value: object, wait: str = "0") -> dict:
        if wait not in ("0", "10", "20", "30"):
            raise ValueError("Choose a supported task wait time.")
        reference = task_reference(value, lookup)
        deadline = monotonic() + int(wait)
        while True:
            payload = self._request(
                "POST", "/tripo/tasks", {"action": "retrieve", lookup: reference}, read_only=True
            )
            result = normalize_task(payload, lookup, reference)
            if result["status"] in {"completed", "failed"} or monotonic() + 2 > deadline:
                return result
            sleep(2)

    def get_tasks(self, lookup: str, values: object) -> list[dict]:
        original = [
            task_reference(value, lookup)
            for value in json_array(values, 1, 100, "original references")
        ]
        unique = list(dict.fromkeys(original))
        payload = self._request(
            "POST",
            "/tripo/tasks",
            {"action": "retrieve_batch", f"{lookup}s": unique},
            read_only=True,
        )
        items = payload.get("items") if isinstance(payload, dict) else None
        if not isinstance(items, list) or len(items) != len(unique):
            raise AceMediaError("The returned batch did not match the submitted references.")
        by_reference = {
            ref: normalize_task(value, lookup, ref)
            for ref, value in zip(unique, items, strict=True)
        }
        return [by_reference[ref] for ref in original]
