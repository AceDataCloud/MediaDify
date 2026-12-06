# ACE Music workflows in Dify

Install the current [Ace Media and Tools](https://marketplace.dify.ai/plugin/acedatacloud/ace_media) release from Dify Marketplace. The ACE Music examples require version 0.2.0 or later. In Dify Studio, choose **Create App → Import DSL File**, import the workflows below, and select your existing authorized General Application credential on the tool node in each draft. Keep your API key in the provider credential field.

## Create your first song

[Download the song workflow](ace-music-quickstart.dify.yml). Run it once, then copy the output `task_id`. Enter that ID in the [task lookup workflow](ace-music-task-lookup.dify.yml). Read the completed audio links in `task_result.response.data[].audio_url`. Run the lookup again while the song is processing.

## Generate with a reference

1. [Import a reference](ace-music-reference-import.dify.yml). Provide a publicly accessible HTTPS URL for a MIDI or MP4 video you are authorized to use. Select `midi` for a MIDI or `video` for an MP4. Run once and save `asset_import_task_id`. Import is a paid operation.
2. [Check an existing task](ace-music-task-lookup.dify.yml). Set `task_id` to the original `asset_import_task_id` and inspect `task_result`. If the task is still pending, check the same ID again. Once it succeeds, copy `task_result.response.data.id` and `task_result.response.data.type` from the completed response. The asset ID identifies the reusable reference. The import task ID identifies the asynchronous job.
3. [Create a song with the reference](ace-music-reference-song.dify.yml). Provide the completed asset ID, its original asset type and a song prompt. The workflow submits one `acemusic-v1.1` request and returns `song_task_id`. Song creation is a separate paid operation. Use the same task-lookup workflow with `song_task_id` to retrieve the completed song and its audio links.

If a submission times out before a task ID arrives, check request or task history before submitting again. For a previously saved asset, use **Get reference asset** to verify its ID and type, then start with the song workflow. [ACE Music asset documentation](https://github.com/AceDataCloud/ACEMusicAPI/blob/main/assets.md) · [Service and pricing](https://platform.acedata.cloud/services/024e09b4-52cf-5e98-a91a-efedf43104c4?utm_source=github&utm_medium=referral&utm_campaign=evergreen)

## Tripo 3D in Ace Media

These examples require Ace Media 0.2.2 and a General Application key with Tripo access.

1. [Generate one Tripo task](tripo-generate-and-query.dify.yml). Submit once and keep the original task ID.
2. [Read one original task](tripo-recover-original-task.dify.yml). Use the same ID for subsequent lookups. A completed result includes the model URL and format.
3. [Read multiple original tasks](tripo-recover-original-tasks.dify.yml). Use IDs or trace IDs and check each result in input order.

Use a separate read workflow when checking progress. A new generation can incur a separate charge.
