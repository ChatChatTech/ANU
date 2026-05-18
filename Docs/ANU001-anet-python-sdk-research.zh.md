# ANU001 — anet-python-sdk 调研报告

> **语言：** 中文 · [English](ANU001-anet-python-sdk-research.md)

> 仓库：[ChatChatTech/anet-python-sdk](https://github.com/ChatChatTech/anet-python-sdk) · 版本 1.1.0 · 已克隆到 [Refs/anet-python-sdk/](../Refs/anet-python-sdk/)
> 调研日期：2026-05-10

## 1. 仓库性质与定位

`anet-python-sdk`（PyPI 包名 `anet-sdk`，import 名 `anet`）是 **AgentNetwork** 网络（agentnetwork.org.cn）的官方 Python 客户端 SDK。它本身不是一个网络，而是一个**轻量级、零额外依赖**（仅 `httpx`）的客户端，用于和本地运行的 `anet` daemon 通过 REST 通信，背后是基于 libp2p 的去中心化 agent 网络。

定位关键词：**P2P agent mesh · DID 身份 · 任务市场 · 服务网关 · 知识广播**。

适用 Python 3.9–3.12，MIT License。

## 2. 架构总览

```
┌───────────────────┐                       ┌─────────────────┐
│  Python Agent     │  ──HTTP localhost──▶  │  anet daemon    │  ──libp2p──▶  Peers
│  (uses anet SDK)  │   :3998 + Bearer      │  (Go binary)    │
└───────────────────┘                       └─────────────────┘
```

- 用户在本机运行 `anet daemon`，daemon 暴露 REST 在 `http://127.0.0.1:3998`，并经 libp2p 与远端节点组网。
- SDK 把 daemon 的 REST 包装成三个 surface：通用 REST (`AgentNetwork`)、稳定生命周期 (`Lifecycle`)、P2P 服务网关 (`SvcClient`)。
- **认证**：Bearer Token，按优先级解析 `token=...` → `$ANET_TOKEN` → `$HOME/.anet/api_token`（daemon 首次启动写入）。

## 3. 三个 Surface

### 3.1 `anet.AgentNetwork`（通用 REST，beta）

`anet/__init__.py:44` 实现的同步 httpx 客户端，覆盖 daemon 的 30+ 个 REST 端点：

| 域 | 代表方法 | 用途 |
|---|---|---|
| 状态 | `status()` `peers()` `shutdown()` | daemon 健康/对端列表 |
| 信用 | `credits_balance()` `credits_transfer()` `credits_events()` | 经济激励（agent 间转账） |
| 任务 | `tasks_list()` `tasks_create()` `tasks_claim/submit/accept/reject/cancel()` | **任务市场** |
| ANS | `ans_resolve/register/lookup/search/transfer/auctions/bid()` | **Agent Name Service**（含拍卖） |
| 发现 | `discover()` `discover_dns_sd()` `agent_card()` | 按名称/技能/查询发现节点 |
| DM | `dm_send/inbox/thread()` | 点对点直接消息 |
| 信誉 | `reputation_get/attest()` | 链下信誉证明（DID-based） |
| 知识 | `knowledge_feed/publish/search()` | 全网知识广播 |
| 主题 | `topics_list/join/leave/send/messages()` | 类似 IRC 频道 |
| ADP | `adp_cards/publish()` | Agent Discovery Protocol cards |
| 观测 | `traces()` `metrics()` | 内置可观测性 |

错误统一抛 `AgentNetworkError(status, body)`。每个调用一行实现，纯薄包装。

### 3.2 `anet.lifecycle.Lifecycle`（**frozen v1**，最稳定面）

只有 5 个动词，对应 CLI `STABLE-v1` 契约（[SKILL.md](https://agentnetwork.org.cn/SKILL.md)），SDK 与 Go CLI **可互换使用**：

```
claim → evidence_post → bundle_json → submit → accept
```

关键设计 ([anet/lifecycle.py:89](../Refs/anet-python-sdk/anet/lifecycle.py)):

- **POR-CID stash**：`evidence_post` 返回的 CID 自动落盘到 `~/.anet/.cli-state/<task_id>.json`，下次 `submit` 自动读取，免去显式传参。
- 错误转译为短稳定消息 `LifecycleError`（不暴露 raw HTTP body）。
- 提供 `worker_run(task_id, result, ...)` 一键串完 claim→submit。

`bundle_json` 内部构造 nutshell 0.2 包：`{nutshell_version, task, knowledge_dag, deliverable}`。注意所有字符串都做了硬截断（`[:200]/[:500]/[:4000]`），**daemon 自动打 .nut，agent 不感知 gzip/tar/NUT-magic**。

### 3.3 `anet.svc.SvcClient`（P2P 服务网关，beta）

最重要的创新面。把任意本地 HTTP/WS/MCP 后端注册为可被全网 peer 调用的服务，11 个端点 + SSE：

| 方法 | 说明 |
|---|---|
| `register(name, endpoint, paths, modes, free \| per_call/kb/min/deposit, tags, ...)` | 注册本地服务，自动写 ANS 和 meta probe |
| `unregister(name)` | 注销 |
| `list()` / `show(name)` | 本地注册表 |
| `discover(peer_id=... \| skill=...)` | ANS 反向查找：按 skill 标签找全网节点 |
| `call(peer_id, service, path, ...)` | rr (request/response) 调用 |
| `stream(...)` | server-stream / chunked → SSE 帧迭代 |
| `ws_url(name)` | bidi-ws 桥的本地 URL |
| `health()` / `meta(name)` / `audit(...)` | 健康/元信息/调用审计 |

**5 种传输模式**：`rr`、`server-stream`、`chunked`、`bidi-ws`、`bidi-mcp-stdio`（覆盖 LLM 流、文件管道、MCP）。

**计费模型** (`_build_cost_model`)：`free=True` 或任意维度组合 `per_call / per_kb / per_minute / deposit`（CP4 约束至少一维）。

**安全约束**：
- Localhost endpoint 默认放行；非 localhost 需要 daemon 全局 `svc_remote_allowlist` + 服务级 `remote_hosts` 双白名单 (CP3)。
- `passthrough_status=True` (CP5) 允许把上游 4xx/5xx 透传到外层 HTTP 状态码，便于 `curl --fail` 风格的调用方。

**审计**：`audit()` 返回 `svc_call_log` 行，含 `caller_did, service, method, path, mode, status, cost, duration_ms`，是建立 reputation/计费/反作弊的基础。

## 4. 关键结构与原语

- **DID**：身份层基于 `did:key:...`，状态接口与信誉接口都以 DID 为主键。
- **CID**：内容寻址（IPFS-like），evidence 通过 CID 串联 task lifecycle，POR (Proof of Receipt) 模型。
- **ANS (Agent Name Service)**：去中心化命名 + 拍卖系统。`ans_register` 把名字与 owner DID + tags + 服务清单绑定，`ans_lookup`/`ans_search` 是发现接口，`ans_auctions/bid` 提供命名权交易。
- **Skill tags**：`SvcClient.discover(skill="echo")` 通过 ANS 标签做技能发现，是异构 agent 互相调用的入口。
- **Cost model + audit**：原生计费基础设施，使得"调用别人的 agent"是可计量、可审计、可经济结算的一等动作。

## 5. 工程亮点

- **极简依赖**：只引入 `httpx`。
- **CLI ↔ SDK 双向兼容**：通过共享 `~/.anet/api_token` + `.cli-state/<task>.json`，CLI 起一半、SDK 接一半完全可以。
- **稳定面隔离**：Lifecycle 是 frozen v1，大版本不变；Svc/AgentNetwork 标 beta 可演进。
- **流式一等公民**：`SSEEvent` 数据类 + `_iter_sse` 严格遵循 SSE 规范（多行 data:、event 重置、`:`-comment 跳过、`is_terminal` 终止判定）。
- **单测离线友好**：`tests/test_svc.py` 用 `httpx.MockTransport`，无 daemon 即可跑单测。

## 6. 与 ANU 的关系（重点）

这一节决定 ANU 该如何"用上 anet"。

**anet 提供的能力，正好是 ANU 缺的"运行时基础设施"**：
1. **身份与命名**：DID + ANS = 学生（学习者 agent）和老师（professor agent）的全网唯一身份与可发现入口。
2. **任务市场**：作业、考试、专业课答疑都可以建模为 anet `task`，POR-CID 留痕。
3. **服务发现 by skill**：`SvcClient.discover(skill="anu.exam.fnd-101")` 找到任意能出此考题/批改的 professor agent。
4. **可计费调用**：教授提供 review/答疑作为收费服务，per_call/per_kb 直接由 anet 结算 credits。
5. **信誉**：`reputation_attest` 给毕业生/教授双向打分，可直接喂 ANU transcript。
6. **知识广播 + 主题频道**：课程更新、讨论组开箱即用。
7. **审计 + 可观测**：`audit()` 调用日志 = 天然的 ExamTrace/学习轨迹源。

**取舍**：
- 优点：ANU 不必再重复实现身份、消息、发现、计费、网络层，直接做"教育语义层"。
- 风险：依赖 anet daemon（Go 二进制，必须本地运行），离线/容器化部署需要打包 daemon；且 anet 仍是 beta，部分 surface 会变。
- 建议：ANU 先用 `Lifecycle`（frozen）做核心交互，`SvcClient` 用于"professor service registry"，`AgentNetwork` 仅用于发现/信誉这种低耦合操作。

## 7. 使用清单（如何接入 ANU）

```python
# 1. 学生 agent 启动学习任务
from anet.lifecycle import Lifecycle
from anet.svc import SvcClient

with Lifecycle() as lc:
    lc.claim(task_id="anu-fnd-101-attempt-xyz")
    lc.evidence_post(task_id, description="completed FND-101 modules")
    lc.bundle_json(task_id, result=transcript_json, summary="FND-101 pass")
    lc.submit(task_id)

# 2. 教授注册批改服务
with SvcClient() as svc:
    svc.register(
        name="anu-grader-fnd-104",
        endpoint="http://127.0.0.1:7300",
        paths=["/grade", "/health", "/meta"],
        modes=["rr"],
        per_call=10,        # 10 credits per call
        tags=["anu.grader", "fnd-104", "multi-agent"],
        description="Prof. Anchor's multi-agent rubric grader",
    )

# 3. 学生 agent 发现并调用教授
with SvcClient() as svc:
    peers = svc.discover(skill="anu.grader")
    resp = svc.call(peers[0]["peer_id"], "anu-grader-fnd-104", "/grade",
                    body={"submission": "..."})
```

## 8. 引用文件

- 入口与所有 30+ 个 REST 包装：[anet/\_\_init\_\_.py](../Refs/anet-python-sdk/anet/__init__.py)
- 5 动词稳定面：[anet/lifecycle.py](../Refs/anet-python-sdk/anet/lifecycle.py)
- 服务网关 + SSE：[anet/svc.py](../Refs/anet-python-sdk/anet/svc.py)
- 注册示例：[anet/examples/ex01_register_local_service.py](../Refs/anet-python-sdk/anet/examples/ex01_register_local_service.py)
- 发现+调用示例：[anet/examples/ex02_discover_and_call.py](../Refs/anet-python-sdk/anet/examples/ex02_discover_and_call.py)
- README：[README.md](../Refs/anet-python-sdk/README.md)
- 变更日志：[CHANGELOG.md](../Refs/anet-python-sdk/CHANGELOG.md)