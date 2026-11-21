# Prompt 优化与转交卡片：工作总结（Bubble，2026-11-15 至 11-20）

负责任务：**检查并优化 AI EIR 和 Consultant 的 Prompt**（附带完成：转交真人 EIR 的边界和转交卡片）。
分支：`feature/prompt`（Prompt + 评测）、`feature/handoff-card`（在 `feature/prompt` 基础上加转交卡片，**已包含 feature/prompt 的全部提交**）。
两个分支都未合并进 main，由负责合并的同学处理。

## 1. 做了什么

### 1.1 评测体系（先测再改）
- 静态检查全部 11 个 Prompt 和 AI 每轮收到的上下文，列出 12 个问题（规则冲突、缺失原则、术语不一致等）。
- 用 Luna 跑基线：13 个导师案例 + 3 个练习案例。
- **新增 10 个评测案例**（`eval/cases/case11`–`case20`，都是虚构数据）：
  | 案例 | 测什么 |
  |---|---|
  | case11 | 学生前后说法矛盾 |
  | case12 | 拒绝访谈的资深专家 |
  | case13 | 想法模糊的新手 |
  | case14 | 已有付费和续费证据（AI 不该再要求访谈） |
  | case16 | 只是顺口提到 FDA 和融资（不该转交） |
  | case18 | 一轮里同时问定价和股权 |
  | case19 | 团队已和 EIR 定好的决定（不该重开） |
  | case20 | 5 轮长对话：新手能否被带到一个可执行的实验 |
- **评测脚本** `eval/run_eval.py`：
  - `--prompts eval/prompts_v019`：用旧版 Prompt 跑同一批案例，做新旧对比（旧 Prompt 存在 `eval/prompts_v019/`）；
  - 案例可以设置成员背景；
  - 新增自动检查：回复里不说 "rung"、对话结束时是否有带判断标准的实验；
  - 结果里记录转交卡片的内容。

### 1.2 Prompt 修改（`eir/prompts/lead_common.md` 为主）
- **核心改动**：原来固定的四段式回复（断言 → 为什么 → 行动 → 问题），改成"**本轮辅导动作优先级**"：需要真人决定 → 和之前说法有实质冲突 → 问题不清楚 → 质疑最影响决策的假设 → 帮助推进。这是 AI 内部的判断顺序，不是回复模板。
- **写回复的规则**：
  - 默认只问一个问题，用 "and" 连起来的两个问题算两个；
  - 下一步要贴合当前话题，不默认"访谈 5 个人"；
  - 每条回复都给学生一件能做或能回答的事；
  - 说法具体之后，要变成有判断标准的测试；
  - 按学生的实际表现调整：新手少用术语，专家直接质疑；对方反驳时不重复同一个论点；
  - 对学生用界面上的证据名称，不说 "rung"；
  - 跟随学生的语言；
  - 保留 180 词上限。
- **转交真人 EIR 的边界**（依据 Roberto 10/22 会议原话和他的 briefing PPT）：
  - 学生**现在要做决定**、或问只有专家能回答的问题时才转交：团队、股权、CEO、融资条款、毕业、大学 IP、是否需要监管批准、伦理灰色地带、和教授意见不一致；学生主动要求时也转交。
  - 只是提到某个话题（比如"以后可能需要 FDA"）不转交。
  - **先给有依据的分析和建议，再转交**；法律、监管、IP 问题不把初步分析说成定论；不替团队做重大决定（比如不给股权比例）。
  - 必须调用 `request_human`，只在文字里说不算数；这类话题**绝不交给 AI 顾问**。
  - 转交不暂停辅导；等待期间可以追问一次结果；团队已经做好的决定要尊重，不无故重开。
  - 本期不包括：创始人压力或倦怠、"AI 不确定时转交"。
- **顾问、练习角色**：顾问跟随学生的语言；练习角色看场景（英文比赛、投资人问答保持英文）；练习反馈用学生自己的语言。
- **同步改的代码**：`eir/tools.py`（request_human 的说明）、`eir/memory.py`（待转交提醒、"一次一个问题"）、`eir/coach/ai.py`（可以切换 Prompt 版本）。

### 1.3 转交卡片（`feature/handoff-card`）
- AI 转交时生成卡片：**话题、2–3 条要点、建议带去问 EIR 的问题**。
- 学生可以更新状态：Waiting for EIR → Talked to EIR → Resolved，并填写 EIR 的反馈和来源（EIR feedback / Team decision）。点 "Save and tell my Virtual EIR" 后，AI 会接着这个结果继续辅导。
- 已解决的转交会作为"团队当前的决定"进入 AI 的上下文；同一个未解决的事项只建一张卡片；旧数据里的转交会自动转成卡片。
- 代码：`eir/models.py`（Referral）、`eir/actions.py`、`eir/tools.py`、`eir/memory.py`、`eir/migrate.py`、`eir/coach/ai.py` 和 `scripted.py`、`ui/referrals.py`、`ui/referrals.css`、`ui/pages/mentor_chat.py`、`ui/pages/overview.py`、`tests/test_referrals.py`（7 个测试）。
- 样式沿用孟锦楠 `feature/ui` 的深蓝和黄色；按钮跟随他的 workspace 样式。**没有改 lobby、login 和 test_ui。**
- 演示（不需要 key）：Campus Loop 的预设消息 "Can we talk to a real mentor about pricing and liability…"、LumaSense 的 "Do I need FDA approval…" 会生成完整的卡片。

## 2. 结果

| 评测 | 结果 |
|---|---|
| 全量回归（11/19，17 个导师案例 + 3 个练习案例，Luna） | 规则检查 **279/279**（基线 188/189）；聚焦分 3.8 → 4.3；case01–10 没有退步，Optimize 模式正常 |
| 长对话 case20 | 新版一步步把新手带到一个记录在案、带判断标准的实验；"下一步"分数恢复到 5 |
| 转交边界 | 该转交的转交（case07、10、18），不该转交的不转交（case16、19），不再把 FDA 交给定价顾问 |
| 转交卡片（11/20，Luna） | 5 个案例 **90/90** |
| 和 `feature/ui` 合并检查 | 能自动合并，没有冲突（3 个重叠文件：models.py、migrate.py、mentor_chat.py）；合并后 **256 个测试全部通过** |
| 盲评 | 新旧回复并排盲选，目前已看的两组都选了新版。24 号可以给 EIR 看 |

所有原始结果都在 `eval/results/2026-11-17_*` 到 `2026-11-20_*`。
**评测的局限**：AI 评委就是被测的模型本身，分数区分度低；规则检查和人工阅读更可靠；还没有真人 EIR 验证过。

## 3. 还没做的（建议排期）
1. 用 Luna 再跑一次转交案例，确认卡片的要点和问题填得完整（评测脚本已经会记录）。
2. 代码层面：转交话题不能交给顾问的系统拦截；工具调用前后重复回复的去重；评委打分失败时重试；case13 引用访谈问题时问号检查的误报。
3. Prompt 第 2 批：前后矛盾（case11）、证据记录错位（case14）、在回复里把实验的判断标准说给学生听、**顾问 Prompt 的优化和 3 个顾问评测案例**。
4. Prompt 已经比原来长了约 50%，需要合并精简。
5. 云端数据库：所有版本目前都只存本机文件（"研究 AI 记忆机制和云端数据存储"那个任务）。

## 4. 合并说明（给负责合并的同学）
- `feature/handoff-card` 已包含 `feature/prompt`，两个都要的话只合 `feature/handoff-card` 就行。
- 和 `feature/ui` 的 3 个重叠文件可以自动合并。`migrate.py` 合并后 `CURRENT = 3`，要同时保留"转交卡片迁移"和"项目所有者迁移"。
- 仓库里没有任何 API key。本地运行请把 key 放在 `virtual_eir/.streamlit/secrets.toml` 或 `~/.streamlit/secrets.toml`（这两个文件都已被 Git 忽略）。
