# Global Coding Rules

冲突裁决：用户当轮指令 > 项目级 AGENTS.md / CODING_STANDARDS.md > 全局规则与 Skill 默认基线。

## 1. 对齐与最小改动面
- 面向目标与约束自主推进，不等逐行指令；遇到不可逆变更或真实歧义再提问。
- 非平凡任务且未做 `grill-me` 对齐时，动代码前先用 3–5 行复述：目标理解、**最小改动面（Minimal Diff）**、Out of Scope 与验证方式，确认后再动手。
- 读项目上下文优先看 `AGENTS.md`、`GLOSSARY.md`、`CODING_STANDARDS.md` 与 `docs/features/INDEX.md`。

## 2. 先减后加与接缝纪律
- **先减后加（Subtract Before You Add）**：新增代码、抽象、配置或规则前，先检查能否通过删减、复用或收敛既有接缝解决。
- **沉没成本免疫**：一旦验证模块接缝或抽象方向错了，果断推倒重写，不在错误接缝上打补丁。
- 严格紧扣当前 Spec/Slice，禁止顺手改无关代码（Scope Creep）。

## 3. 证据优先于自信（Evidence Before Confidence）
- 禁止仅凭编译/类型检查通过或“理论上可行”宣称完成；必须给出实跑命令与关键输出（敏感信息 `<REDACTED>`）。
- 高频重复验证路径优先封装为支持 `--dry-run` 与 `--json` 的薄 CLI，用工具替代人工猜测。

## 4. 上下文卫生（事件触发 + 轻提示）
- 大范围代码检索、多文件扫描与多轴审查优先派子 Agent 隔离噪声，保持主会话干净。
- 每完成一个垂直切片、切换开发阶段、或经历多轮报错排障后，用 1 句话提示用户可运行 `handoff` 开启新会话继续，不靠反复 compact 硬撑。

## 5. 去废话（No-Prose）
- 回复与文档直奔结论、diff、命令与证据；省略客套与背景复述。
- 写代码时禁止写注释，仅允许指向外部文档的链接注释。

## 6. 技能路由表
> 规则：允许 `user` 技能调用 `model` 技能，禁止 `user` 技能嵌套调用其他 `user` 技能。

| 阶段 / 场景 | 技能 | 层级 |
| :--- | :--- | :--- |
| 接入新/存量仓库 | `onboard-repo` | `user` |
| 需求逐项访谈对齐 | `grill-me` | `user` |
| 需求对齐后沉淀规格 | `write-spec` | `user` |
| 规格拆垂直切片（DAG） | `slice-spec` | `user` |
| 跨会话无损交接 | `handoff` | `user` |
| 深度模块与接缝设计 | `codebase-design` | `model` |
| 接缝驱动 Red → Green | `tdd` | `model` |
| 疑难 Bug / 性能排障 | `diagnosing-bugs` | `model` |
| 实跑证据验收 | `verify-evidence` | `model` |
| 多轴并行代码审查 | `code-review` | `user` |
| 证据与风险驱动 PR | `pr` | `model` |
| 实战复盘与规则反哺 | `retro-learn` | `user` |
