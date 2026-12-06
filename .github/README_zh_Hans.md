<!-- Generated from readme/README_zh_Hans.md by AceDataCloud/Index plans/plugin-readme-audit/render_channel_readmes.py. -->

# Ace 媒体与工具 Dify 插件

一个 **Ace Data Cloud** 供应商整合 **26 个服务系列的 130 个当前原生工具**，覆盖图片、视频、音乐、语音、面部处理与搜索。每个服务保留独立工具名和参数，只需在供应商中配置一个通用应用 API Key。

**GPT Image 选项：**2.5/2.6 支持 `xhigh`、`max` 画质；2.6 还支持构图复杂度和 GIF 帧参数。2.6 静态编辑可使用与第一张参考图同尺寸的透明 PNG 标注层。GIF 不能与标注、输出压缩或中间预览图同用。运行前请确认模型权限和当前价格。

[源码](https://github.com/AceDataCloud/MediaDify) · [反馈](https://github.com/AceDataCloud/MediaDify/issues) · [English](README.md) · dev@acedata.cloud

## 1. 安装并授权

### 从 Dify Marketplace 安装

在 Dify Marketplace 打开 [Ace 媒体与工具](https://marketplace.dify.ai/plugin/acedatacloud/ace_media)，选择 **Install（安装）** 和目标工作区。

### 本地安装

若工作区允许安装本地包，从 [GitHub Releases](https://github.com/AceDataCloud/MediaDify/releases/latest) 下载 `.difypkg`。在 Dify 选择 **Plugins → Install Plugins → Local Package**，上传下载的文件。

### 配置工具凭据

打开 **Integrations → Tools → Ace 媒体与工具**，按以下步骤保存凭据。聊天模型使用独立的 Ace Data Cloud 模型供应商。

1. 登录 [Ace Data Cloud 我的应用](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen)，打开**通用应用**。若没有这个卡片，点击**初始化通用应用**。如果应用卡片还没有密钥，点击 **Create API Key** 创建默认密钥，再复制；如需另建带有效期、用量与 API 限制的密钥，使用 **Manage Keys → Create**。
2. 在 Dify 供应商凭据窗口粘贴原始 API Token，不加 `Bearer` 或引号，不使用平台管理 Token，并限制谁能使用该凭据。
3. 保存一次。保存只读 `/v1/models`，不运行生成、面部处理或搜索；Key 必须允许读取该目录。保存成功只证明 Key 可验证，不代表所有服务权限和余额都充足。

![复制已有 Key 或打开管理密钥](https://raw.githubusercontent.com/AceDataCloud/SunoDify/8d3d03570e73324220f111f7fe343da0792a8071/_assets/tutorial/get-api-key-en.png)

![创建独立的应用 Key](https://raw.githubusercontent.com/AceDataCloud/SunoDify/8d3d03570e73324220f111f7fe343da0792a8071/_assets/tutorial/create-api-key-en.png)

任务或人设删除工具要求显式确认标志和目标资源 ID，请只允许工作流需要的操作。

使用具有所选服务权限的**通用应用 Key**。启用 Allowed APIs 时，允许工作流涉及的生成/操作接口、同服务任务查询接口，以及只读模型目录。单服务专用 Key 无法覆盖全部 26 个系列。插件免费，API 调用按账号当前价格计费；生成、声音操作、上传和搜索可能分别计费。

## 选择服务工具

在工具选择器中搜索服务名，使用原有参数控件。当前包含：

常用入口分为 **图像**（GPT Image、Nano Banana、Qwen Image、Seedream 等）、**视频与 3D**（Grok Video、Veo、Kling、Wan、MiniMax、Tripo 等）、**音乐与语音**（Suno、ACE Music、Fish Audio 等）以及 **搜索与面部处理**。以下清单列出完整覆盖。

| 服务 | 当前原生工具数 | 实现来源 |
|---|---:|---|
| Face Transform | 1 | [Source adapter](https://github.com/AceDataCloud/FaceDify) |
| Fish Audio | 6 | [Source adapter](https://github.com/AceDataCloud/FishAudioDify) |
| Flux | 5 | [Source adapter](https://github.com/AceDataCloud/FluxDify) |
| GPT Image | 5 | [Source adapter](https://github.com/AceDataCloud/GPTImageDify) |
| Google Search | 1 | [Source adapter](https://github.com/AceDataCloud/GoogleSearchDify) |
| Grok Video（3 个视频工具、1 个旧聊天工具） | 4 | [Source adapter](https://github.com/AceDataCloud/GrokDify) |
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

模型下拉框和运行时校验按具体操作的公开 API 定义同步，不只列热门型号。图片、视频继续使用相应原生工具，模型价格和能力不会根据名称猜测。

## Face Transform

使用有相应 Face API 权限的应用 Key。活体检测的 `face_model_version` 使用字符串 `"3.0"`。已保存工作流里的数字模型版本会转为字符串。换脸默认异步；将 **Asynchronous Swap** 设为 `false` 可等待响应。未完成时请保留原任务 ID。[Face API](https://platform.acedata.cloud/api/v1/services/face-change/?lang=en)

## 补充视频操作

Digital Human 和 Maestro 是固定服务操作，不会伪造为模型 ID。Digital Human 使用源图片/视频及驱动音频，或文本加自有声音 ID；声音克隆工具只用于获授权样本。已弃用且不影响输出的引擎/分辨率选项不会伪装成有效选择。Dreamina 按公开合同向 `/dreamina/videos` 发送 `omnihuman-1.5`；Gemini 向 `/gemini/videos` 发送 `omni-flash`，引用视频编辑时必须同时提供图片。

Maestro 支持生成、改编、编辑和延长；修改已有作品需要原 `ref_task_id`，每个任务只指定一个输出语言。Digital Human/Maestro 的历史工具查询当前账号的最近任务，不冒充按 ID 数组批量查找；Dreamina/Gemini 的批量工具则明确接收 ID。输入图片/音频回显不算新生成视频；已处理 Dreamina 的 `done` 完成态及 Maestro 的 `output_url` 成片字段。

同步还会按 API 操作核对完整公开媒体目录；出现没有适配器的新操作时会失败并要求审核。标准 OpenAI 语音合成、转写和 Embedding 由配套模型供应商源码承载；源码覆盖不代表它已在市场发布。

## MiniMax 任务工具

**List Tasks** 只读列出任务，使用 `retrieve_batch`。查询单个任务请用 **Retrieve Task**；删除请用 **Delete Task**，并填写一个任务 ID 和明确确认。旧工作流若用 List Tasks 的动作选择器查询或删除，请改用对应的专用工具。生成内容必须包含非空文本；首尾帧不能与参考素材混用。

## Tripo 3D

三个 Tripo 原生工具包括单次文本、单图或多视图生成，以及按任务 ID 或 Trace ID 查询原任务。批量查询按输入顺序返回。完成结果提供模型文件、格式、可选预览和资产列表，也能读回已存在的模型处理或动画任务。[Tripo API](https://docs.acedata.cloud/openapi/tripo.json)

## 生成并查询第一首歌

在 **Studio** 选择 **Create App → Import DSL File**，导入[生成歌曲工作流](https://raw.githubusercontent.com/AceDataCloud/MediaDify/main/examples/ace-music-quickstart.dify.yml)。在 **按描述生成歌曲** 节点选择已保存的凭据。示例使用 `acemusic-v1.1`，运行一次后复制输出的 `task_id`。

导入[原任务查询工作流](https://raw.githubusercontent.com/AceDataCloud/MediaDify/main/examples/ace-music-task-lookup.dify.yml)，输入上一步的任务 ID。查看 `task_result.state`，从 `task_result.response.data[].audio_url` 打开音频。任务进行中时，只用原 ID 重跑查询；部分成功也可能保留一首可播放音轨。

其他异步操作应将创建节点的 `task_id` 或 Trace ID 绑定到同服务的查询工具，若支持有界等待可按需使用。搜索等同步工具直接返回结果。创建超时且未拿到任务 ID 时，先查请求或任务历史，再决定是否重提。

ACE Music 支持从公网 HTTPS URL 导入已开放的 MIDI、图片或视频素材。待导入完成后，将素材 ID 和类型传给 v1.1 创作工具。导入参考 MP3 使用独立工具。只使用有权处理的素材和声音。[参考素材工作流](https://github.com/AceDataCloud/MediaDify/blob/main/examples/README.md) · [ACE Music 操作指南](https://github.com/AceDataCloud/ACEMusicDify)

## 将聊天工作流迁移到 Ace Data Cloud 模型供应商

新聊天工作流请添加原生 **LLM** 节点，选择 [Ace Data Cloud](https://marketplace.dify.ai/plugin/acedatacloud/acedatacloud) 和实际需要的 Grok 模型 ID。当前市场版的预设范围有限。所需模型在工作区可选并通过验证前，沿用现有工作流。

过渡期间保留已有的 `grok_chat_completions` 节点。LLM 节点输出文本或结构化结果，旧工具还返回完整的 `result` 和 `data`。请先复制工作流，将下游文本或 JSON 字段绑定到 LLM 结果。若原工作流读取响应元数据、传递 `response_format` 或指定调用某个工具，先验证可用的替代行为再切换。视频生成和任务查询继续使用现有工具 ID。

## 迁移现有工作流

安装本包不会迁移现有工作流。先复制工作流用于测试，再把原供应商节点替换为 **Ace 媒体与工具 → 同名工具**，转移参数绑定并选择获授权通用 Key。先验证草稿，再切换生产；即使工具 ID 相同，供应商和凭据标识也不同。不要批量重写共享工作流或卸载旧插件。

以下 9 个旧源码工具对应的生产公开 API 已标记 **Deprecated**，不再纳入新包；插件不会擅自替换模型或接口：

| 历史工具 ID | 已弃用公开 API |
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

其他公开 API 仍保留各自 Alpha/Beta/Production 状态，使用实验性操作前请查看当前文档并验证工作流。

## 隐私与限制

请求固定发往 HTTPS `api.acedata.cloud`，包括 API Key、提示词、歌词、查询、引用 URL 及所选操作参数。面部工具可能处理可识别照片与面部关键点；图片、声音等输入也可能包含个人或生物特征信息。请确保素材权利与必要同意。详见完整[隐私政策](../PRIVACY.md)。

插件不新增数据库、分析统计或遥测，也不主动记录凭据和原始 API 错误。Dify 按工作区设置保留流程数据；卸载插件不会删除 Dify 或 API 侧已有记录。

- 保存失败：检查原始应用 Key、有效期、模型目录权限和网络。
- 401/403：检查所选服务的权限、Allowed APIs、内容规则和余额，不要发送 Key 给他人。
- 429：降低并发、稍后再试；不确定是否受理的创建请求应先核对历史。
- 结果未完成：继续查询同服务原任务 ID，保留 trace ID。

## 维护和验证

共享网络、任务与错误逻辑只保留一份，服务专用参数适配和工具控件沿用原实现。保留 MIT 许可及源码来源记录。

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

测试通过 Dify SDK 加载工具定义，并用离线响应验证任务处理、请求契约和模型选项。

每日源码任务只读公开元数据，更新模型选项并在变化时创建待审核的 Dev bot PR。遇到接口或默认模型弃用会停下交由审核，不自动换模型；市场审核和工作区升级仍须正常完成。
