# Mobile Desktop Agent

一个运行在 macOS 本地的 AI Native 桌面执行助手。用户通过手机风格的 Web 聊天界面输入自然语言指令，OpenClaw 负责理解意图、选择 Skill、执行任务以及处理重试或澄清，执行过程和结果会实时返回页面并保存到本地历史记录。

当前项目支持：

- 在腾讯视频/QQLIVE 中搜索影片并尝试全屏播放。
- 创建或发起腾讯会议。
- 使用会议号加入腾讯会议。
- 通过后台页面查看历史命令、执行状态、技能、耗时和错误。

> 项目处于早期开发阶段。桌面自动化依赖应用界面、登录状态和 macOS 权限，不建议直接用于无人值守的关键任务。

- 前台聊天页面：`http://127.0.0.1:8787/`
- 后台历史页面：`http://127.0.0.1:8787/admin`
- 产品设计文档：[Markdown](docs/mobile-desktop-agent-product-design.md) / [HTML](docs/mobile-desktop-agent-product-design.html)

## 架构

```mermaid
flowchart LR
  User["用户"] --> UI["手机风格 Web UI"]
  UI --> Channel["FastAPI Web Channel"]
  Channel --> OpenClaw["OpenClaw Agent"]
  OpenClaw --> Policy["意图理解 / Skill 选择 / 重试 / 澄清"]
  Policy --> Skills["OpenClaw Skills"]
  Skills --> CLI["app.skill_cli"]
  CLI --> Apps["QQLIVE / TencentMeeting"]
  Channel --> History["SQLite 命令历史"]
  History --> Admin["后台页面"]
```

架构遵循以下边界：

- **Web Channel**：只负责接收命令、调用 OpenClaw、记录事件并向页面推送结果。
- **OpenClaw**：系统唯一的任务编排大脑，负责意图理解、Skill 选择、重试、fallback 和参数澄清。
- **OpenClaw Skills**：描述能力边界并调用确定性的本机执行入口。
- **`app.skill_cli`**：根据明确的 Skill 名称执行桌面自动化，不负责自然语言路由。
- **Executors**：封装 QQLIVE 和腾讯会议的具体 macOS 自动化步骤。

Web Channel 不会在 OpenClaw 未执行时自行调用本地 executor，也不会把普通聊天回复误判为任务完成。

## 当前 Skills

| Skill | 用途 | 必要参数 |
|---|---|---|
| `qqlive-play-movie` | 搜索并播放 QQLIVE 影片 | `movie_query` |
| `tencent-meeting-create` | 创建或发起快速会议 | 无 |
| `tencent-meeting-join` | 加入腾讯会议 | `meeting_id` |

示例指令：

```text
搜索阿甘正传并全屏播放
创建一个腾讯会议
加入腾讯会议 123 456 789
```

## 环境要求

- macOS
- Python 3.9 或更高版本
- OpenClaw CLI
- 腾讯视频/QQLIVE
- 腾讯会议

确认 OpenClaw 可用：

```bash
openclaw --version
openclaw agents list
```

默认使用 OpenClaw 的 `main` agent。也可以通过环境变量指定其他 agent：

```bash
export OPENCLAW_AGENT=main
export MOBILE_DESKTOP_AGENT_HOME="/path/to/mobile-desktop-agent"
```

## 安装

克隆仓库并进入项目目录：

```bash
git clone <your-repository-url>
cd mobile-desktop-agent
```

创建虚拟环境并安装依赖：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
```

如需 OCR 相关依赖：

```bash
.venv/bin/python -m pip install -e '.[ocr]'
```

## 安装 OpenClaw Skills

将项目内的三个 Skill 安装到目标 agent：

```bash
openclaw skills install ./openclaw-skills/qqlive-play-movie --agent main --force
openclaw skills install ./openclaw-skills/tencent-meeting-create --agent main --force
openclaw skills install ./openclaw-skills/tencent-meeting-join --agent main --force
```

确认 Skill 已就绪：

```bash
openclaw skills check --agent main
openclaw skills info qqlive-play-movie --agent main
openclaw skills info tencent-meeting-create --agent main
openclaw skills info tencent-meeting-join --agent main
```

如果使用的不是 `main` agent，请同时修改安装命令中的 `--agent` 并设置 `OPENCLAW_AGENT`。

`MOBILE_DESKTOP_AGENT_HOME` 必须指向当前项目的绝对路径，OpenClaw Skills 会通过它找到虚拟环境和 `app.skill_cli`。

## macOS 权限

桌面自动化需要为启动服务的终端、IDE 或宿主进程授予以下权限：

- 系统设置 → 隐私与安全性 → 辅助功能
- 系统设置 → 隐私与安全性 → 输入监控
- 系统设置 → 隐私与安全性 → 屏幕录制

权限变更后通常需要重启终端或服务进程。

如果应用安装路径不是默认路径，可以设置：

```bash
export TENCENT_VIDEO_APP_PATH="/Applications/QQLIVE.app"
export TENCENT_MEETING_APP_PATH="/Applications/TencentMeeting.app"
```

## 启动

```bash
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8787
```

本机浏览器访问：

```text
http://127.0.0.1:8787/
```

手机和 Mac 处于同一局域网时，可先获取 Mac IP：

```bash
ipconfig getifaddr en0
```

然后在手机浏览器访问：

```text
http://<Mac局域网IP>:8787/
```

## 健康检查

```bash
curl http://127.0.0.1:8787/api/health
```

响应会显示 OpenClaw、QQLIVE 和腾讯会议是否可用。

## API

| 路径 | 方法 | 说明 |
|---|---|---|
| `/` | GET | 前台聊天页面 |
| `/admin` | GET | 命令历史页面 |
| `/api/health` | GET | 依赖健康检查 |
| `/api/tasks` | POST | 创建命令任务 |
| `/api/tasks/{task_id}` | GET | 查询任务详情 |
| `/api/history` | GET | 查询历史任务 |
| `/ws/tasks/{task_id}` | WebSocket | 接收任务过程和结果 |

创建任务示例：

```bash
curl -X POST http://127.0.0.1:8787/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"command":"创建一个腾讯会议"}'
```

## 项目结构

```text
app/
├── main.py                 # FastAPI Web Channel 和 API
├── openclaw_runner.py      # OpenClaw CLI 调用及结构化结果解析
├── channel_task_manager.py # 任务状态、事件和订阅管理
├── skill_cli.py            # OpenClaw Skills 的本机执行入口
├── history.py              # SQLite 历史记录
├── executors/              # QQLIVE 和腾讯会议自动化
├── desktop/                # macOS 应用发现、控制、截图和 OpenClaw 辅助
└── static/                 # 前台聊天 UI 和后台页面

openclaw-skills/             # 可安装到 OpenClaw 的本机 Skills
tests/                       # pytest 测试
docs/                        # 产品设计、架构和验证资料
```

## 测试

运行全部测试：

```bash
.venv/bin/python -m pytest -q
```

单独验证 Skill CLI：

```bash
.venv/bin/python -m app.skill_cli tencent-meeting-join --args-json '{}'
```

缺少会议号时应返回结构化错误，而不是启动应用或报告成功。

## 数据与隐私

- 命令历史默认保存在本地 `data/commands.sqlite`。
- 用户指令会发送给本机配置的 OpenClaw agent 及其模型提供方，请根据自己的 OpenClaw 配置评估数据边界。
- 本项目不会主动上传 SQLite 历史文件，但推送 GitHub 前应确保 `data/`、数据库文件、日志和截图已被 `.gitignore` 排除。
- 截图可能包含敏感桌面信息，不应提交到公开仓库。

## 安全说明

当前版本主要面向本机和可信局域网使用：

- Web 服务尚未提供登录认证。
- 使用 `--host 0.0.0.0` 会让同一网络中的设备尝试访问服务。
- 不要将端口直接暴露到公网。
- 不要给 Skill 或 executor 添加任意命令执行能力。
- 新增高风险操作时，应加入确认、权限范围和审计记录。

## 已知限制

- QQLIVE 和腾讯会议的 UI 更新可能导致按钮定位失效。
- 应用必须已安装，部分流程要求用户已登录。
- macOS 辅助功能或输入监控权限缺失时，点击和键盘输入会失败。
- 当前桌面任务串行执行，以避免多个应用争夺前台焦点。
- “任务成功”目前依赖 Skill 返回的结构化结果；后续还需要增强截图/OCR 状态验证。

## 路线图

- [ ] 使用 OCR/视觉定位替换更多固定坐标点击。
- [ ] 对搜索词、播放状态和入会状态增加视觉验证。
- [ ] 后台页面支持事件详情、截图预览和任务重试。
- [ ] 增加认证和更明确的局域网访问控制。
- [ ] 增加日历、文件、浏览器和办公应用 Skills。
- [ ] 完善 Skill 版本管理、安装脚本和发布流程。

## 贡献

欢迎通过 Issue 或 Pull Request 提交：

- 可复现的应用兼容性问题。
- 更可靠的 macOS 可访问性或视觉定位方案。
- 新的 OpenClaw Skill。
- 测试、文档和安全改进。

提交代码前请运行：

```bash
.venv/bin/python -m pytest -q
```

建议每个 Pull Request 聚焦一个明确问题，并说明测试环境、复现步骤和验证结果。

## License

仓库公开前请添加合适的 `LICENSE` 文件，并在此处声明许可证。若暂无明确选择，不要默认假设项目可以自由商用或再分发。
