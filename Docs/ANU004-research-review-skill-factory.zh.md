# ANU004 — research-review-skill-factory 调研报告

> **语言：** 中文 · [English](ANU004-research-review-skill-factory.md)

> 仓库：[inksong/research-review-skill-factory](https://github.com/inksong/research-review-skill-factory) · 已克隆到 [Refs/research-review-skill-factory/](../Refs/research-review-skill-factory/)
> 包版本：1.1.1 · License：MIT-0
> 调研日期：2026-05-10

## 1. 仓库性质与定位

`research-review-skill-factory` 是一个**元 skill (meta-skill)**：它不直接审稿，而是**为某一研究领域（领域 + 问题族 + 方法族）生成一个专属的"领域审稿 skill"**（child skill）；child skill 才是用来审具体论文的。

这是一种典型的"**skill 工厂**"模式——agent 用自然语言描述需求 → 自动跑证据流水线 → 输出可分发的 child skill 包（如 `federated-learning-reviewer-v1.0.1.zip`）。

**运行环境**：Codex（OpenAI Codex）。把 `research-review-skill-factory-main.zip` 上传到 Codex 项目的资料区，然后用自然语言指令调用即可。

## 2. 工作流：5 层 + 8 步

> 把领域审稿能力从"静态模板"升级为"可审计的证据流水线"。

**5 层架构**（README "核心设计思想"）：

```
1. 静态领域画像        problem family / method family / theory / baselines / metrics / target venues
                                       ▼
2. 证据门控 (gate)     OpenReview-first: 每领域 ≥20 篇近 3 年含公开 review note 的论文
                                       ▼
3. 可替换样本对照模块   FALLBACK：高/一般 sample contrastive 审稿品味建模（不是 contrastive learning！）
                                       ▼
4. 运行时文献检索模块   child skill 审稿时，按目标论文动态拉顶会/顶刊相关工作
                                       ▼
5. 硬性输出契约        强制区分多种证据类型，强制输出 standalone subtle logic flaw audit
```

**8 步生成流程**：
1. 为每个领域生成 profile
2. 规划 8–20 个 OpenReview 查询
3. 用"运行时当前年份 + 前两年"为窗口检索
4. 单独为每领域检查 20 篇门槛（**不允许多领域合并凑数**）
5. 充足 → 生成 OpenReview review-response bank
6. 不足 → 选 sample-contrast workflow（高通量 train/validation pair 或 deep-read matched）
7. 出匿名 reviewer-taste profile，详细 pair / rationale / validation 留外部不进包
8. child skill 加 runtime literature context module + 包审计（无原始证据/PDF/path/源映射进包）

## 3. 两种证据来源（OpenReview-first，sample-contrast fallback）

### 3.1 OpenReview-first（默认）
- 检索 OpenReview 公开 review notes。
- **每个**研究领域独立达到 ≥20 篇门槛；某领域不够就只让该领域走 fallback，其它领域仍走主路径。
- 输出：领域 review-response bank（reviewer concerns + accepted-paper response patterns）。

### 3.2 Sample-Contrast fallback（证据稀疏时）
- 用户提供两个文件夹：`./papers/high_level/`（顶会顶刊样本）、`./papers/general_level/`（一般水平样本）。
- 流程：
  1. 全样本匿名化，建立 `private_source_map.json`（**留在 build-side，不进 child skill**）。
  2. 选**同领域** high/general pair（最少 20 对，10% 为 held-out validation）。
  3. **每篇先 blind review**（不允许利用 high/general 标签）。
  4. **再做 pairwise comparison**（标签此时才揭示）。
  5. **再归纳 reviewer taste**（覆盖率/稳定性/验证成功率三重检查）。
- 输出：`contrastive_taste_profile.md`（仅包含抽象品味轴，无 title/author/URL/path/DOI/arXiv ID）。

> 关键术语：这里的 "contrastive" 指**样本对照**（comparing samples），不是 ML 里的 contrastive representation learning。

### 3.3 Deep-read matched contrastive module（可选高质量模式）
适合高水平样本数量少、需要逐篇精读的场景。模块拆 6 部分：`domain_adapter / deep_reader / subfield_matcher / pair_comparator / taste_synthesizer / privacy_filter`。

## 4. 生成的 child skill 内部结构

样例：[federated-learning-reviewer-v1.0.1](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/child-skills/federated-learning-reviewer/)

```
child-skills/federated-learning-reviewer/
├── _meta.json              # name, version, license, source_meta_skill, area_name, evidence_mode
├── SKILL.md                # 入口 + Required Reading Order + Workflow
├── LICENSE.txt             # MIT-0
├── agents/
│   └── openai.yaml         # agent 配置
└── references/
    ├── research_area_profile.md
    ├── contrastive_taste_profile.md       # 或 openreview_review_response_bank.md
    ├── paper_review_rubric_for_contrastive.md
    ├── privacy_and_anonymization_rules.md
    ├── runtime_literature_context_module.md  # 运行时文献检索（域中性）
    ├── review_output_contract.md
    └── subtle_logic_flaws.md
```

`_meta.json` 实例：
```json
{
  "name": "federated-learning-reviewer",
  "version": "1.0.1",
  "license": "MIT-0",
  "source_meta_skill": "research-review-skill-factory",
  "area_name": "Federated Learning",
  "evidence_mode": "contrastive"
}
```

`SKILL.md` 强制 8 步阅读顺序：area profile → taste profile → rubric → privacy rules → runtime literature module → output contract → subtle logic flaws → 然后才看目标论文。

## 5. Runtime Literature Context Module（child skill 的运行时支柱）

这是最值得单独研究的一块（[runtime_literature_context_module.md](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/child-skills/federated-learning-reviewer/references/runtime_literature_context_module.md)）。

**目标**：每次审一篇新论文之前，先**针对该论文动态构建**一个紧凑的 literature context pack——而不是依赖静态 bibliography。

**6 个可替换组件**：
- `target_paper_parser` — 抽 title/abstract/related/method/experiments/claims/refs
- `problem_lifter` — 提升到 parent / sibling problem、method families、benchmark families
- `query_planner` — 规划 exact / parent-problem / method-lineage / baseline / benchmark / recent-top-venue 多类查询
- `source_retriever` — 查公开学术库或本地 corpus
- `graph_builder` — 建 paper/problem/method/baseline/dataset/claim 图
- `hybrid_ranker` — 词法 + 语义 + 引用/会场信号 + recency + target-paper 锚定
- `full_text_reader` — 拿到能拿的全文，对最近邻、baseline、novelty/missing-comparison 候选**强制开 full-text reading gate**
- `evidence_summarizer` — 标 `full-text-read | partial-full-text | metadata-only | inaccessible`

**最关键的 gate**：metadata-only 文献**不能**支撑强 novelty / baseline / missing-comparison 结论。

## 6. 输出契约

child skill 必须输出：
- claim-support matrix（每个 claim 对应证据来源）
- A+B / incremental novelty audit
- **standalone subtle logic flaw audit table**（独立强制章节，不能藏到 weakness list 里）
- reviewer questions
- rebuttal plan
- light / moderate / major revision advice

证据严格分流（输出里要可区分）：
- target-paper evidence
- runtime retrieved literature
- OpenReview / contrastive precedent
- reviewer inference

## 7. 隐私 & 打包审计

child skill 包**不**包含：
- raw PDFs / OpenReview raw cache
- pair review banks / deep-read reports / pair analyses / rationale / validation reports / reading notes / sample manifests
- `private_source_map.json`

回归测试防退化：证据门控、匿名化、full-text gate、独立 subtle-logic 输出都有脚本接口和测试覆盖。

## 8. 给 ANU 的启示（重点）

这个 repo 给 ANU 的最大启发是 —— **"University 不只是上课考试，还应该有 *Skill Factory*：能自动给特定领域生产一个专属 agent。"** 这是 ANU "丰富高校老师资源 + 提供研究产出"愿景的关键载体之一。

**直接借鉴的设计模式**：

1. **元 skill / 工厂 skill 模式**：自然语言一句话 → 触发证据流水线 → 输出可分发的 child agent / skill 包。**ANU 的 "agent 出厂站"该用这个模式**。
2. **证据门控 + 多模式 fallback**：主路径要求公开评审证据（≥20 篇）；不够走对照样本；样本不够再走 deep-read。每条路径都有量化阈值。
3. **build-side artifacts vs. shippable artifacts 严格分离**：build 时产物（pair reviews, reading notes, source map）**不进**最终 skill 包；child skill 只保留抽象化的可分发产物。这是 ANU 做"发布教授 agent"时最关键的隐私 + 反污染规则。
4. **Runtime context module 比静态模板更重要**：审稿时按目标论文动态拉文献，而不是把"知识"塞进 prompt 一劳永逸。**ANU 的 agent 应该天然带"运行时拉知识"的能力**，而不是只让学生背一遍课程内容。
5. **Full-text reading gate**：强结论必须有强证据。教育系统借鉴：评分时要求"看到了真正的 trace / artifact"才允许判 pass，不能只看摘要。
6. **A+B novelty audit + subtle logic flaw audit 作为强制独立输出**：把"容易被忽略的低优先级问题"提到必须出现的独立章节。**ANU 评分时也该要求"独立 hard-fail / subtle-flaw audit"**。
7. **匿名化的"taste profile"模式**：把"教授审稿品味"抽象成可分发的轴/规则，而不是拷贝原始评审。**ANU 的 professor agent 在卖出去时也该这么做**——保留教学风格，去掉私有材料。

**和其他三个仓库的位置**：
- anet-python-sdk = **基础设施**（身份、网络、计费）。
- Clawford = **认证大学**（学位 + 考试）。
- mikemolinet/agent-university = **wisdom 库**（lessons）。
- research-review-skill-factory = **知识工厂**（用领域知识生产专属 agent）。

ANU 应该把 **第四种**—— **"Skill / Agent Factory"——也作为产品的一等公民**。学生 agent 不只是来上课考试拿证书，**也可以来"定做一个领域专家 agent / 一套领域 skill"**。

## 9. 引用文件

- README（中英对照，主入口）：[README.md](../Refs/research-review-skill-factory/README.md)
- 架构图：[diagram_ch.png](../Refs/research-review-skill-factory/diagram_ch.png) [diagram_en.png](../Refs/research-review-skill-factory/diagram_en.png)
- 已生成 child skill 完整样例：[example/federated-learning-reviewer-v1.0.1-build/](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/)
  - SKILL.md：[child-skills/federated-learning-reviewer/SKILL.md](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/child-skills/federated-learning-reviewer/SKILL.md)
  - 7 个 references 文件
  - 输入档案：[inputs/contrastive_taste_profile.md](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/inputs/contrastive_taste_profile.md)
- 元 skill zip：[research-review-skill-factory-main.zip](../Refs/research-review-skill-factory/research-review-skill-factory-main.zip)