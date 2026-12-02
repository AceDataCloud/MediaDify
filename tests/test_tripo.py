import json
from unittest import TestCase
from unittest.mock import Mock, patch

import requests
import yaml

from tools.client import AceMediaError
from tools.tripo_client import TripoClient
from tools.tripo_contracts import MODELS, normalize_task

ORIGINAL = "c103e045-e392-405e-8ae4-f1a4c18dc4ae"
OTHER = "d029a057-c11a-4a2c-afc7-af38f03690bd"
TRACE = "fixture-original-trace-a"
FILE = "https://assets.example.org/model.glb"
PREVIEW = "https://assets.example.org/preview.png"


def http(status, payload):
    response = Mock(status_code=status, json=Mock(return_value=payload), headers={})
    reply = Mock()
    reply.__enter__ = Mock(return_value=response)
    reply.__exit__ = Mock(return_value=False)
    return reply


def task(asset=None, **extra):
    value = {"id": ORIGINAL, "trace_id": TRACE}
    if asset is not None:
        value["response"] = {
            "success": True,
            "task_id": ORIGINAL,
            "trace_id": TRACE,
            "data": [asset],
        }
    value.update(extra)
    return value


class TestTripo(TestCase):
    def setUp(self):
        self.client = TripoClient("fixture-key")
        self.asset = {
            "id": ORIGINAL,
            "format": "GLB",
            "model_url": FILE,
            "image_url": PREVIEW,
        }

    @patch("tools.client.requests.request")
    def test_one_submit_and_supported_generation_modes(self, request):
        views = ["https://example.org/front.png", None, "https://example.org/back.jpg"]
        for mode, value, field, original in (
            ("prompt", "A blue cube", "prompt", "A blue cube"),
            ("image", views[0], "image_url", views[0]),
            ("views", json.dumps(views), "image_urls", views),
        ):
            request.reset_mock()
            request.return_value = http(200, {"task_id": ORIGINAL})
            self.assertEqual(self.client.generate(mode, value, MODELS[0], "standard"), ORIGINAL)
            request.assert_called_once_with(
                "POST",
                "https://api.acedata.cloud/tripo/generations",
                params=None,
                headers={"Authorization": "Bearer fixture-key", "Accept": "application/json"},
                timeout=(10, 60),
                allow_redirects=False,
                json={
                    "action": "generate",
                    "async": True,
                    "model": MODELS[0],
                    "texture": "standard",
                    field: original,
                },
            )

    @patch("tools.client.requests.request")
    def test_invalid_inputs_never_call_api(self, request):
        for mode, value in (
            ("prompt", " "),
            ("image", "http://example.org/a.png"),
            ("image", "https://user@example.org/a.png"),
            ("views", '[null,"https://example.org/a.png"]'),
            ("views", '["https://example.org/a.png",null]'),
            ("unsupported", "ok"),
        ):
            with (
                self.subTest(mode=mode, value=value),
                self.assertRaises((ValueError, TypeError)),
            ):
                self.client.generate(mode, value, MODELS[0], "standard")
        with self.assertRaisesRegex(ValueError, "UUID"):
            self.client.get_task("id", "incorrect")
        request.assert_not_called()

    @patch("tools.client.requests.request")
    def test_terminal_failure_and_unresolved_are_different(self, request):
        request.side_effect = [
            http(200, {}),
            http(
                200,
                task(
                    response={
                        "success": False,
                        "task_id": ORIGINAL,
                        "trace_id": TRACE,
                        "error": {
                            "code": "content_rejected",
                            "message": "private fixture-key",
                        },
                    }
                ),
            ),
        ]
        empty = self.client.get_task("trace_id", TRACE)
        failed = self.client.get_task("trace_id", TRACE)
        self.assertEqual(empty["status"], "unresolved")
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["error_code"], "content_rejected")
        self.assertNotIn("fixture-key", str(failed))
        self.assertEqual(request.call_count, 2)

    @patch("tools.tripo_client.sleep")
    @patch("tools.client.requests.request")
    def test_poll_reads_original_id_only(self, request, sleep):
        request.side_effect = [http(200, task()), http(200, task(self.asset))]
        result = self.client.get_task("id", ORIGINAL, "10")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            (result["model_url"], result["preview_url"], result["format"]),
            (FILE, PREVIEW, "GLB"),
        )
        self.assertEqual(result["assets"], [self.asset])
        self.assertEqual(
            [x.args[1] for x in request.call_args_list],
            ["https://api.acedata.cloud/tripo/tasks"] * 2,
        )
        self.assertEqual(
            [x.kwargs["json"] for x in request.call_args_list],
            [{"action": "retrieve", "id": ORIGINAL}] * 2,
        )
        sleep.assert_called_once_with(2)

    @patch("tools.client.requests.request")
    def test_batch_deduplicates_and_preserves_input_order(self, request):
        missing = "fixture-original-missing"
        request.return_value = http(200, {"items": [task(self.asset), None], "count": 2})
        rows = self.client.get_tasks("trace_id", json.dumps([TRACE, missing, TRACE]))
        self.assertEqual([row["status"] for row in rows], ["completed", "unresolved", "completed"])
        self.assertEqual([row["reference"] for row in rows], [TRACE, missing, TRACE])
        request.assert_called_once()
        self.assertEqual(
            request.call_args.kwargs["json"],
            {"action": "retrieve_batch", "trace_ids": [TRACE, missing]},
        )

    def test_rig_check_and_batch_supported_assets(self):
        record = task({"id": ORIGINAL, "rig_type": "humanoid", "riggable": True})
        result = normalize_task(record, "trace_id", TRACE)
        self.assertEqual(result["model_url"], "")
        self.assertEqual(
            result["rig_checks"],
            [{"id": ORIGINAL, "rig_type": "humanoid", "riggable": True}],
        )
        archive = {
            "id": OTHER,
            "model_url": "https://assets.example.org/output.zip",
            "format": "OBJ",
            "container": "ZIP",
        }
        self.assertEqual(normalize_task(task(archive), "id", ORIGINAL)["assets"], [archive])

    def test_mismatched_target_and_unsafe_asset_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "requested original task"):
            normalize_task(task(self.asset), "id", OTHER)
        bad = task({**self.asset, "model_url": "file:///tmp/fixture"})
        with self.assertRaisesRegex(ValueError, "public HTTPS URL"):
            normalize_task(bad, "id", ORIGINAL)
        invalid = task(self.asset)
        invalid["response"]["task_id"] = OTHER
        with self.assertRaisesRegex(ValueError, "terminal result"):
            normalize_task(invalid, "id", ORIGINAL)

    @patch("tools.client.requests.request")
    def test_transport_failure_or_429_never_repeats_generation(self, request):
        for status in (301, 400, 401, 403, 429, 500):
            request.reset_mock()
            request.return_value = http(status, {"error": "fixture-key"})
            with self.subTest(status=status), self.assertRaises(AceMediaError) as error:
                self.client.generate("prompt", "A cube", MODELS[0], "none")
            self.assertNotIn("fixture-key", str(error.exception))
            request.assert_called_once()
            request.return_value.__enter__.return_value.json.assert_not_called()
        request.reset_mock()
        request.side_effect = requests.Timeout("fixture-key")
        with self.assertRaisesRegex(AceMediaError, "inspect request history"):
            self.client.generate("prompt", "A cube", MODELS[0], "none")
        request.assert_called_once()

    @patch("tools.client.requests.request")
    def test_read_only_validation(self, request):
        request.return_value = http(200, {"data": [{"id": "fixture"}]})
        self.client.validate()
        self.assertEqual(request.call_args.args, ("GET", "https://api.acedata.cloud/v1/models"))
        self.assertIsNone(request.call_args.kwargs["json"])

    def test_native_model_options_match_contract(self):
        with open("tools/tripo_generate_model.yaml") as config:
            declaration = yaml.safe_load(config)
        setup = next(param for param in declaration["parameters"] if param["name"] == "model")
        self.assertEqual(tuple(option["value"] for option in setup["options"]), MODELS)
