# 本机助手产品设计文档

版本：v0.1  
日期：2026-06-05  
项目：Mobile Desktop Agent / 本机助手

## 1. 产品概述

本机助手是一个运行在 Mac 本地的自然语言桌面任务执行产品。用户通过手机风格的网页聊天界面输入指令，系统将指令路由给 OpenClaw，并调用本机桌面自动化能力完成腾讯视频/QQLIVE 播放、腾讯会议创建、腾讯会议加入等任务，同时将执行过程和结果回传到聊天界面与后台历史页面。

产品的核心价值是把“手机输入一句话”和“Mac 真实执行任务”连接起来，让用户不需要手动切换应用、搜索、点击、创建会议，而是通过一个轻量的本地助手完成跨应用操作。

## 2. 产品定位

### 2.1 定位一句话

面向个人 Mac 用户的本地自然语言桌面执行助手，用手机式聊天入口远程指挥 Mac 应用完成具体任务。

### 2.2 不是什么

- 不是通用云端聊天机器人。
- 不是远程桌面工具。
- 不是腾讯视频或腾讯会议的官方客户端替代品。
- 不是完全脱离本机权限和应用状态的自动化平台。

### 2.3 核心差异

- 本地执行：任务真实发生在用户 Mac 上。
- 手机入口：前端以手机 App 的形态承载命令输入和过程反馈。
- OpenClaw 大脑：OpenClaw 负责理解指令和任务编排，Web 服务作为 Channel。
- Skill 化能力：播放电影、创建会议、加入会议等能力拆成独立技能，便于维护和运营。

## 3. 目标用户与使用场景

### 3.1 目标用户

- 有 Mac、腾讯视频、腾讯会议使用需求的个人用户。
- 希望用自然语言快速触发本机应用操作的用户。
- 需要在手机或浏览器中查看任务执行状态的用户。
- 后续可扩展到办公助理、会议助理、影音控制、家庭中控等场景。

### 3.2 典型场景

| 场景 | 用户指令 | 系统行为 |
|---|---|---|
| 播放影片 | 搜索阿甘正传并全屏播放 | 打开 QQLIVE，清空搜索框，搜索影片，点击播放，尝试全屏 |
| 创建会议 | 创建一个腾讯会议 | 打开腾讯会议，点击快速会议/发起会议入口 |
| 加入会议 | 加入腾讯会议 123 456 789 | 打开腾讯会议，进入加入会议流程并输入会议号 |
| 查看历史 | 打开后台页面 | 查看所有命令状态、耗时、错误和技能 |

## 4. 产品目标

### 4.1 v0.1 目标

- 提供一个可用的手机 App 风格聊天界面。
- 支持自然语言提交本机任务。
- 支持任务过程和结果在同一条助手消息中展示。
- 支持后台历史统计页面。
- 接入 OpenClaw，并把任务理解、技能选择、重试和 fallback 决策统一交给 OpenClaw，避免 Web Channel 重新变成隐形大脑。
- 将当前三类任务能力抽象为独立技能。

### 4.2 成功标准

- 用户可以通过浏览器访问本机助手页面。
- 用户输入支持的命令后，Mac 能真实执行对应任务。
- 执行失败时展示明确错误，而不是假成功。
- 历史页面能展示每条命令、状态、耗时和错误。
- 新增能力时优先新增 Skill，而不是修改前端交互逻辑。

## 5. 功能设计

### 5.1 前台聊天界面

前台是一个手机 App 风格的聊天界面，承担人机交互入口职责。

核心功能：

- 输入自然语言指令。
- 快捷按钮触发常用命令。
- 显示 OpenClaw、QQLIVE、腾讯会议连接状态。
- 用户消息以右侧气泡展示。
- 助手消息以卡片展示执行过程和结果。
- 每条指令只生成一条助手回复，过程更新在同一卡片内。
- 聊天区域内部滚动，不拉伸整页高度。

### 5.2 任务执行能力

当前支持三类任务：

- `qqlive-play-movie`：搜索并播放腾讯视频/QQLIVE 内容。
- `tencent-meeting-create`：创建/发起腾讯会议。
- `tencent-meeting-join`：加入指定腾讯会议。

### 5.3 后台历史页面

后台页面路径：`/admin`

核心功能：

- 查看所有命令。
- 按状态过滤：全部、运行中、成功、失败。
- 展示创建时间、命令内容、状态、选中技能、耗时、错误信息。
- 为后续运营统计、失败分析、能力优化提供数据基础。

### 5.4 健康检查

接口：`/api/health`

检查项：

- OpenClaw 是否可用。
- QQLIVE 是否安装。
- 腾讯会议是否安装。

## 6. 信息架构

```mermaid
flowchart TB
  A["用户"] --> B["手机风格 Web 聊天界面"]
  B --> C["FastAPI Web Channel Adapter"]
  C --> D["Command History SQLite"]
  C --> E["OpenClaw Runner"]
  E --> F["OpenClaw Agent"]
  F --> G["OpenClaw Skills"]
  G --> I["QQLIVE 自动化"]
  G --> J["腾讯会议自动化"]
  D --> K["后台历史页面 /admin"]
```

## 7. 架构设计

### 7.1 分层架构

```mermaid
graph LR
  UI["交互层\n手机 App 风格聊天 UI"] --> Channel["Channel 层\nFastAPI + WebSocket"]
  Channel --> Brain["大脑层\nOpenClaw Agent"]
  Brain --> Policy["编排策略\n意图理解 / 技能选择 / fallback / 重试"]
  Policy --> Skills["技能层\nOpenClaw Skills"]
  Skills --> Apps["本机应用\nQQLIVE / TencentMeeting"]
  Channel --> Store["数据层\nSQLite History"]
  Store --> Admin["后台管理页"]
```

### 7.2 各层职责

| 层级 | 模块 | 职责 |
|---|---|---|
| 交互层 | `app/static/index.html`、`app.js`、`styles.css` | 命令输入、过程展示、结果展示 |
| Channel 层 | `app/main.py`、`ChannelTaskManager` | 接收命令、创建任务、WebSocket 推送、历史记录 |
| 大脑层 | `OpenClawRunner` / OpenClaw Agent | 调用 OpenClaw agent，由 OpenClaw 完成意图理解、技能选择、fallback 和重试 |
| 技能层 | `openclaw-skills/*` | 定义独立能力边界、执行规范、失败处理和结果结构 |
| 技能实现层 | `VideoExecutor`、`MeetingExecutor` | 作为 OpenClaw Skill 可调用的本机执行实现，不参与 Web Channel 决策 |
| 数据层 | `CommandHistory` | SQLite 持久化命令、事件、结果、错误 |
| 后台层 | `admin.html`、`admin.js` | 历史查看和状态过滤 |

### 7.3 AI Native 执行策略

目标架构必须坚持一个原则：Web Channel 不做任务决策。

1. Web Channel 接收用户命令，只负责创建任务、记录历史、转发消息、展示事件。
2. OpenClaw 接收命令并理解用户意图。
3. OpenClaw 根据技能描述、上下文、依赖状态和执行结果选择合适 Skill。
4. 如果某个 Skill 失败，是否重试、换用替代 Skill、请求用户补充信息，都由 OpenClaw 决定。
5. Skill 可以调用本机执行器，例如 QQLIVE 自动化或腾讯会议自动化，但这些执行器只是工具实现，不是系统大脑。
6. Web Channel 只接受 OpenClaw 返回的结构化事件和最终结果；没有执行证据时标记为失败或等待 OpenClaw 给出澄清。

这比 Web 后端自行 fallback 更 AI Native：推理、规划、工具选择和异常恢复都集中在 OpenClaw，大幅降低 Channel 层耦合。

## 8. 核心流程

### 8.1 命令执行流程

```mermaid
sequenceDiagram
  participant U as 用户
  participant UI as Web 聊天界面
  participant API as FastAPI Channel
  participant DB as SQLite History
  participant OC as OpenClaw Runner
  participant SK as OpenClaw Skill
  participant APP as 本机应用

  U->>UI: 输入指令
  UI->>API: POST /api/tasks
  API->>DB: 创建 queued 命令
  API-->>UI: 返回 task id
  UI->>API: WebSocket 订阅任务
  API->>DB: 标记 running
  API->>OC: 发送命令给 OpenClaw
  OC->>OC: 理解意图并选择 Skill
  OC->>SK: 调用技能
  SK->>APP: 执行桌面自动化
  APP-->>SK: 返回结果或错误
  alt 技能成功
    SK-->>OC: 返回 events/result
  else 技能失败
    OC->>OC: 决定重试、替代 Skill 或澄清
    OC-->>API: 返回失败/澄清/重试结果
  end
  OC-->>API: 返回结构化事件和最终状态
  API->>DB: 保存事件和结果
  API-->>UI: 推送过程和最终状态
```

### 8.2 QQLIVE 播放流程

```mermaid
flowchart TD
  A["解析影片名"] --> B["打开并激活 QQLIVE"]
  B --> C["点击搜索框"]
  C --> D["Command+A 全选旧关键词"]
  D --> E["粘贴新影片名"]
  E --> F["回车搜索"]
  F --> G["尝试点击多个播放候选位置"]
  G --> H["按 F 尝试全屏"]
  H --> I["截图留证"]
  I --> J{"是否有异常"}
  J -->|否| K["返回成功结果"]
  J -->|是| L["返回失败原因"]
```

## 9. 数据设计

### 9.1 commands

| 字段 | 说明 |
|---|---|
| `id` | 命令 ID |
| `raw_command` | 用户原始指令 |
| `status` | `queued`、`running`、`succeeded`、`failed` |
| `selected_skill` | 选中的技能 |
| `result_json` | 最终结果 |
| `error` | 错误信息 |
| `created_at` | 创建时间 |
| `started_at` | 开始时间 |
| `finished_at` | 结束时间 |

### 9.2 command_events

| 字段 | 说明 |
|---|---|
| `id` | 事件 ID |
| `command_id` | 命令 ID |
| `stage` | 阶段，例如 accepted、searching、playing、failed |
| `message` | 面向用户的过程说明 |
| `data_json` | 扩展数据 |
| `created_at` | 事件时间 |

## 10. 接口设计

| 接口 | 方法 | 说明 |
|---|---|---|
| `/` | GET | 前台聊天页面 |
| `/admin` | GET | 后台历史页面 |
| `/api/health` | GET | 依赖健康检查 |
| `/api/tasks` | POST | 创建任务 |
| `/api/tasks/{task_id}` | GET | 获取任务详情 |
| `/api/history` | GET | 获取历史命令 |
| `/ws/tasks/{task_id}` | WebSocket | 订阅任务事件 |

## 11. 使用方式

### 11.1 启动服务

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8787
```

### 11.2 打开页面

本机访问：

```text
http://127.0.0.1:8787
```

手机访问：

```bash
ipconfig getifaddr en0
```

然后打开：

```text
http://<Mac局域网IP>:8787
```

### 11.3 常用指令

```text
搜索阿甘正传并全屏播放
创建一个腾讯会议
加入腾讯会议 123 456 789
```

### 11.4 后台查看

```text
http://127.0.0.1:8787/admin
```

## 12. 权限与依赖

### 12.1 本机依赖

- OpenClaw CLI
- QQLIVE / 腾讯视频
- TencentMeeting / 腾讯会议
- Python 环境和项目依赖

### 12.2 macOS 权限

必须给运行服务的终端或 Codex 相关进程授权：

- 辅助功能
- 输入监控
- 屏幕录制

### 12.3 配置项

```bash
export TENCENT_VIDEO_APP_PATH=/Applications/QQLIVE.app
export TENCENT_MEETING_APP_PATH=/Applications/TencentMeeting.app
export OPENCLAW_AGENT=main
```

## 13. 风险与限制

| 风险 | 表现 | 应对 |
|---|---|---|
| 桌面 UI 变化 | 坐标点击失效 | 后续升级为 OCR/视觉定位 |
| 搜索框焦点不稳定 | 关键词未输入或残留 | 使用覆盖粘贴，必要时重置搜索页面 |
| macOS 权限不足 | 无法点击或输入 | 健康检查和错误提示 |
| OpenClaw 未注册本地 Skill | 只回复不执行 | 将本机执行能力注册为 OpenClaw Skill；Web Channel 不自行 fallback |
| 多任务并发 | 应用窗口互相抢焦点 | 当前串行执行，后续做队列和锁 |
| 网络或登录状态 | 腾讯客户端未登录 | 失败提示，后续增加登录状态检测 |

## 14. 产品指标

### 14.1 可用性指标

- 支持命令成功率。
- 任务平均完成时间。
- 失败原因分布。
- QQLIVE 播放点击成功率。
- 腾讯会议创建/加入成功率。

### 14.2 体验指标

- 用户从输入到看到首条反馈的耗时。
- 单条消息内过程展示是否清晰。
- 后台历史是否能定位失败原因。

## 15. 后续迭代计划

### 15.1 v0.2：提升执行可靠性

- QQLIVE 播放按钮升级为 OCR/视觉定位。
- 搜索框输入后做截图/OCR 验证。
- 腾讯会议按钮使用更稳定的可访问性定位。
- 失败时保存截图和窗口信息。

### 15.2 v0.3：完整 OpenClaw Skill 化

- 将 `qqlive-play-movie`、`tencent-meeting-create`、`tencent-meeting-join` 注册到 OpenClaw agent。
- 让 OpenClaw 完成技能选择、调用、重试、fallback 和澄清。
- 移除 Web Channel 层的本地 intent fallback，只保留通道、历史和事件展示能力。

### 15.3 v0.4：运营后台

- 历史详情展开。
- 失败截图预览。
- 命令重试。
- 技能成功率统计。
- 高频命令模板管理。

### 15.4 v0.5：更多本机技能

- 日历/提醒事项。
- 文件查找和打开。
- 浏览器网页操作。
- 音量、投屏、窗口控制。
- 飞书/微信/邮件辅助。

## 16. 验收标准

- 首页可以正常输入和提交命令。
- 每条命令只生成一条助手执行卡片。
- 支持的三类命令可以进入对应执行流程。
- 空结果不会被标记为成功。
- `/admin` 能看到历史命令。
- `/api/health` 能正确显示依赖状态。
- 自动化失败时返回可读错误。
- 全量测试通过。

## 17. 产品分层示意

```mermaid
flowchart LR
  P["用户意图"] --> C["Channel\n手机聊天页面"]
  C --> O["OpenClaw\n理解与编排"]
  O --> S["Skills\n能力插件"]
  S --> M["Mac Apps\n真实执行"]
  M --> R["结果与证据"]
  R --> C
```

## 18. 总结

本机助手当前处于原型到 v0.1 产品化之间：界面、任务流、历史记录和 OpenClaw 接入已经具备。下一阶段的重点不是继续堆功能，而是把本机执行能力正式注册为 OpenClaw Skills，让 OpenClaw 统一负责技能选择、fallback、重试和澄清。这样系统才能从“能跑的演示”变成真正 AI Native、可扩展、可运营、可维护的本地智能执行平台。
