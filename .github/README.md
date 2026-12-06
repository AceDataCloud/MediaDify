<!-- Generated from README.md by AceDataCloud/Index plans/plugin-readme-audit/render_channel_readmes.py. -->

# Ace Media and Tools for Dify

One **Ace Data Cloud** provider brings **130 native tools across 26 service families** into Dify. It consolidates the existing image, video, music, speech, face and search integrations. Each service keeps its own tool names and controls; one General application API key is configured on the provider.

**GPT Image options:** 2.5/2.6 models support `xhigh` and `max` quality; 2.6 also supports composition complexity and GIF frame controls. Static 2.6 edits can use a transparent PNG annotation layer matching the first reference image. GIF cannot be combined with annotation, output compression or partial images. Check model access and current pricing before running a workflow.

[Source](https://github.com/AceDataCloud/MediaDify) · [Issues](https://github.com/AceDataCloud/MediaDify/issues) · [Simplified Chinese](README_zh_Hans.md) · dev@acedata.cloud

## 1. Install and authorize

### Install from Dify Marketplace

Open [Ace Media and Tools](https://marketplace.dify.ai/plugin/acedatacloud/ace_media) in Dify Marketplace, select **Install**, and choose your workspace.

### Install a local package

If your workspace allows local packages, download the `.difypkg` from [GitHub Releases](https://github.com/AceDataCloud/MediaDify/releases/latest). In Dify, choose **Plugins → Install Plugins → Local Package** and upload the file.

### Configure the tool credential

Open **Integrations → Tools → Ace Media and Tools** to configure your key. Use the separate Ace Data Cloud model provider for chat models.

1. Sign in at [Ace Data Cloud Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen) and open **General Application**. If it is missing, select **Initialize General Application**. If the application card has no key, select **Create API Key** to create its default key, then copy it. To create an additional key with an appropriate expiry and usage/API limits, use **Manage Keys → Create**.
2. In the Dify provider credential dialog, paste the **raw API token**, without `Bearer` or quotes. Do not use a platform management token. Restrict who may use the Dify credential.
3. Save once. Saving only reads `/v1/models`; it does not generate media or run face/search tools. The key must be permitted to read that catalog. Saving validates the key, not entitlement or balance for every service.

![Copy an existing key or open Manage Keys](https://raw.githubusercontent.com/AceDataCloud/SunoDify/8d3d03570e73324220f111f7fe343da0792a8071/_assets/tutorial/get-api-key-en.png)

![Create a separate application key](https://raw.githubusercontent.com/AceDataCloud/SunoDify/8d3d03570e73324220f111f7fe343da0792a8071/_assets/tutorial/create-api-key-en.png)

Task/persona deletion tools require an explicit confirmation flag and the selected resource ID. Enable only the operations your workflow needs.

Use a **General Application** key with access to the services you select. If Allowed APIs are restricted, permit the actual generation/operation endpoints and task-query endpoints used by your workflow, as well as the read-only model catalog. A service-specific key cannot cover all 26 families. API calls use current account pricing; a free plugin does not make generation, voice operations, uploads or search free.

## Select the service tool

Search for the service in the Dify tool picker. The collection covers **images** (GPT Image, Nano Banana, Qwen Image, Seedream and more), **video and 3D** (Grok Video, Veo, Kling, Wan, MiniMax, Tripo and more), **music and speech** (Suno, ACE Music, Fish Audio and more), or **search and face tools**.

| Service | Active native tools | Implementation provenance |
|---|---:|---|
| Face Transform | 1 | [Source adapter](https://github.com/AceDataCloud/FaceDify) |
| Fish Audio | 6 | [Source adapter](https://github.com/AceDataCloud/FishAudioDify) |
| Flux | 5 | [Source adapter](https://github.com/AceDataCloud/FluxDify) |
| GPT Image | 5 | [Source adapter](https://github.com/AceDataCloud/GPTImageDify) |
| Google Search | 1 | [Source adapter](https://github.com/AceDataCloud/GoogleSearchDify) |
| Grok Video (3 video tools, 1 legacy chat tool) | 4 | [Source adapter](https://github.com/AceDataCloud/GrokDify) |
| Hailuo | 3 | [Source adapter](https://github.com/AceDataCloud/HailuoDify) |
| HappyHorse | 3 | [Source adapter](https://github.com/AceDataCloud/HappyHorseDify) |
| Kling | 8 | [Source adapter](https://github.com/AceDataCloud/KlingDify) |
| Luma | 3 | [Source adapter](https://github.com/AceDataCloud/LumaDify) |
| Midjourney | 9 | [Source adapter](https://github.com/AceDataCloud/MidjourneyDify) |
| MiniMax | 5 | [Source adapter](https://github.com/AceDataCloud/MiniMaxDify) |
| Nano Banana | 4 | [Source adapter](https://github.com/AceDataCloud/NanoBananaDify) |
| Producer | 7 | [Source adapter](https://github.com/AceDataCloud/ProducerDify) |
| Qwen Image | 3 | [Source adapter](https://github.com/AceDataCloud/QwenImageDify) |
| Seedance | 3 | [Source adapter](https://github.com/AceDataCloud/SeedanceDify) |
| Seedream | 5 | [Source adapter](https://github.com/AceDataCloud/SeedreamDify) |
| Suno | 19 | [Source adapter](https://github.com/AceDataCloud/SunoDify) |
| Veo | 3 | [Source adapter](https://github.com/AceDataCloud/VeoDify) |
| Wan | 4 | [Source adapter](https://github.com/AceDataCloud/WanDify) |
| ACE Music | 12 | [Source adapter](https://github.com/AceDataCloud/ACEMusicDify) |
| Digital Human | 5 | [Public video API](https://platform.acedata.cloud/api/v1/apis/5ced04db-8d92-4a6b-b988-91423dcc1f02/) |
| Dreamina OmniHuman 1.5 | 3 | [Public video API](https://platform.acedata.cloud/api/v1/apis/b3880780-678f-4495-bda7-3a1ecf42781c/) |
| Gemini Omni Flash Video | 3 | [Public video API](https://platform.acedata.cloud/api/v1/apis/d9d2fd18-5b1e-4218-b572-a75cf46f5451/) |
| Tripo 3D | 3 | [Source adapter](https://github.com/AceDataCloud/TripoDify) |
| Maestro | 3 | [Public video API](https://platform.acedata.cloud/api/v1/apis/ab512c42-324c-42e6-8d79-49a5042f3548/) |

Model dropdowns and runtime validation are synchronized from each operation's actual public API definition, not a short popular-model list. Image and video models stay in their native tool interfaces. The source synchronization never guesses a model's price or capabilities from its name.

## Face Transform

Use an application key with access to the selected Face API. Liveness detection takes the string `"3.0"` for `face_model_version`. Saved workflows with a numeric model version are converted to the corresponding string. Face Swap uses asynchronous mode by default. Choose `false` on **Asynchronous Swap** to wait for a response. Keep the original task ID if the response is pending. [Face API definitions](https://platform.acedata.cloud/api/v1/services/face-change/?lang=en)

## Additional video operations

Digital Human and Maestro are fixed service operations, not invented model IDs. Digital Human accepts a source image/video and driving audio, or text with an owned voice ID; its clone-voice tool accepts an authorized voice sample. Deprecated engine/resolution selectors are not exposed as meaningful choices. Dreamina uses the documented `omnihuman-1.5` model at `/dreamina/videos`; Gemini uses `omni-flash` at `/gemini/videos`, with an image required when editing a reference video.

Maestro supports generate/remix/edit/extend, with the original `ref_task_id` required for revisions and exactly one output language. Digital Human and Maestro history tools list the caller's recent tasks; they do not pretend to retrieve a selected ID array. Dreamina/Gemini batch tools explicitly take IDs. Returned reference images/audio are not advertised as newly generated video; Dreamina's documented `done` state and Maestro's delivered `output_url` variants are handled.

The full public media catalog is checked by API operation in addition to existing model lists. New uncovered operations fail the source synchronization for adapter review. Standard OpenAI speech/transcription/embedding interfaces belong to the companion model-provider source; that source-level coverage is not a claim about its current Marketplace release.

## MiniMax task tools

**List Tasks** is read-only and uses `retrieve_batch`. Use **Retrieve Task** for one task, and **Delete Task** only with one task ID and explicit confirmation. Existing workflows that used the List Tasks action selector for retrieval or deletion must switch to the dedicated tool. Generation content requires a non-empty text item; frame inputs cannot be mixed with reference media.

## Tripo 3D

The three Tripo tools submit one text, single-image or multi-view job and recover the original job by task or trace ID. Batch recovery returns each original reference in input order. Completed 3D outputs include the model file URL, format, preview URL if present, and asset list. The lookup also reads results from existing Tripo processing or animation jobs. [Tripo API documentation](https://docs.acedata.cloud/openapi/tripo.json) · [Dify workflow examples](https://github.com/AceDataCloud/MediaDify/blob/main/examples/README.md)

## Create and retrieve your first song

In **Studio**, choose **Create App → Import DSL File** and download [the ACE Music song workflow](https://raw.githubusercontent.com/AceDataCloud/MediaDify/main/examples/ace-music-quickstart.dify.yml). Select your credential on **Create song from idea**. The workflow uses `acemusic-v1.1`. Run it once and copy the returned `task_id`.

Import [the task lookup workflow](https://raw.githubusercontent.com/AceDataCloud/MediaDify/main/examples/ace-music-task-lookup.dify.yml) and enter that ID. Check `task_result.state` and use audio URLs from `task_result.response.data[].audio_url`. While it is processing, run the lookup again with the original ID. A partially completed job can still return a playable track.

For other asynchronous tools, connect the creation node's `task_id` or trace ID to the matching retrieval tool and use bounded waiting where offered. Synchronous tools such as search return a result directly. If a creation request times out, inspect the original request or task history before submitting again.

Reference images, audio and video must be accessible URLs supported by the selected operation. For enabled ACE Music reference types, import a MIDI, image or video from a public HTTPS URL, retrieve your asset, then pair its ID and type when generating a v1.1 song. MP3 track import is a separate operation. Use material and voices you are authorized to process. The plugin passes references to Ace Data Cloud; it does not fetch arbitrary URLs itself. If you supply a callback URL, use a destination you control.

[Reference workflow guide](https://github.com/AceDataCloud/MediaDify/blob/main/examples/README.md) · [ACE Music instructions](https://github.com/AceDataCloud/ACEMusicDify)

## Move chat workflows to the Ace Data Cloud model provider

New chat workflows should add a native **LLM** node and use [Ace Data Cloud](https://marketplace.dify.ai/plugin/acedatacloud/acedatacloud). Choose the exact Grok model ID. The current Marketplace provider has a limited preset list; use the existing workflow until the required model is available and verified in your workspace.

Keep existing `grok_chat_completions` nodes in place during the transition. The native node returns text or structured output instead of the legacy tool's full `result` and `data` objects. In a copy of the workflow, map downstream text or JSON fields to the LLM node's output. If the flow reads response metadata, uses `response_format`, or relies on explicit tool selection, validate an equivalent workflow before replacing the old node. Video creation and task retrieval continue under the existing tool IDs.

## Move existing workflows

Installing this plugin does **not** migrate existing workflows. Duplicate a workflow to test the migration, replace an old provider node with **Ace Media and Tools → the same tool name**, transfer its existing parameter bindings, and select an authorized General application credential. Validate that draft before switching production use. Credential identifiers/provider IDs differ even when the tool ID is retained. Do not rewrite shared workflows or retire old installations in bulk.

Nine old source tools point to APIs already marked **Deprecated** by the public production service. They are intentionally absent from this new package; no replacement model/endpoint is chosen silently:

| Historical tool ID | Deprecated public API |
|---|---|
| `fish_create_voice` | `/fish/voices` |
| `kling_virtual_try_on` | `/kling/virtual-try-on` |
| `kling_apparel` | `/kling/apparel` |
| `kling_voices` | `/kling/voices` |
| `kling_elements` | `/kling/elements` |
| `veo_extend_video` | `/veo/extend` |
| `veo_edit_objects` | `/veo/objects` |
| `veo_reshoot_video` | `/veo/reshoot` |
| `veo_upsample_video` | `/veo/upsample` |

Other public APIs retain their current Alpha/Beta/Production status. Consult the selected API's documentation and validate the intended workflow before relying on an experimental operation.

## Privacy and operational limits

The network recipient is the fixed HTTPS host `api.acedata.cloud`. Prompts, lyrics, queries, reference URLs and requested operation parameters are sent there with the API key. Face tools can process identifiable face images and facial landmarks; images, voices and other inputs may contain personal or biometric data. Only use authorized material and appropriate consent. Read the complete [Privacy policy](../PRIVACY.md).

The plugin adds no database, analytics or telemetry and does not intentionally log credentials or raw API errors. Dify retains workflow data under your workspace settings. Removing a plugin does not erase Dify or API-side records.

| Symptom | Action |
|---|---|
| Credential Save fails | Check the raw application key, expiry, `/v1/models` access and network. |
| A selected service returns 401/403 | Check that service's permissions, Allowed APIs, content rules and balance. Do not share your key. |
| 429 | Reduce concurrency and retry later; do not repeat an uncertain creation request blindly. |
| Missing or pending output | Query the original task in the same service and preserve its trace ID. |
| Model option missing after a new launch | Update to a reviewed package generated from the current public API definitions. |

## Maintenance and validation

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
