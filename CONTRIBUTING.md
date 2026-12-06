# Maintain Ace Media and Tools

The shared transport/task/error handling is implemented once; service-specific parameter adapters and original native tool controls are retained. The included MIT license and source-provenance ledger preserve attribution.

```sh
python -m pip install -r requirements.txt pytest ruff
python -m pytest
ruff check .
ruff format --check .
python scripts/sync_models.py --refresh
python scripts/sync_models.py --check
python scripts/check_media_coverage.py --refresh
dify plugin package . -o ../ace_media.difypkg
```

Tests load the tool definitions through the Dify SDK and cover task handling, request contracts, and model options with offline responses.

The daily source workflow reads only public metadata, regenerates model options and opens a reviewed bot PR when data changes. Deprecated APIs or a retired default stop synchronization for review rather than silently switching models. Official package review and workspace upgrades still apply.
