# 4.4 规则去向

[原始文件](archive/game-visual-4.4.zh.md)来自 [95c4e8d9](https://github.com/Asun28/game3d-studio/commit/95c4e8d9d9d1c7eb314179b8f0e77306d2e31dd1)，仅用于复核和恢复。归档保留原始字节，文件名避开自动发现。当前入口是 [仓库维护](../AGENTS.md) 和 [游戏生产](../SKILL.md)。下游游戏继续使用自己的规则和任务记录。

下表覆盖原版的全部 306 行，区间包括标题与空行。每行列出当前有效的主入口和复核重点。脚本示例中的游戏路径与候选编号只适用于原示例。

| 原行号 | 当前入口 | 保留的行为 |
| --- | --- | --- |
| 1–14 | [游戏任务](../SKILL.md)、[续做](../references/continuity.md) | 按范围恢复，保留硬件与技术选择、人工关口、预算、隐私和旧存档 |
| 15–20 | [研究](../SKILL.md)、[选型](../references/source-selection.md) | 两份网址清单只在有需求时打开，先核查许可和适用性 |
| 21–22 | [材质](../references/pbr-materials.md) | 局部替换保护区和终版反向复测 |
| 23–43 | [玩法导演](../references/play-direction.md) | 六种职责、两种选择、预测、反例和回退 |
| 44–60 | [首玩](../references/play-direction.md)、[样本绑定](../references/continuity.md) | 干净入口、独立参与者、匿名包、冻结预测与分类 |
| 61–71 | [动机](../references/player-motivation.md) | 教学、选择、失败、再玩、授权留存及自愿分享 |
| 72–77 | [验证工具](../references/automation.md)、[故障注入](../references/play-systems.md) | 正反例、显式失败、三模式、隔离与恢复 |
| 78–95 | [系统实验](../references/play-systems.md) | 手感、资产、世界、模拟、性能对照及原始采样 |
| 96–116 | [技术准入](../references/technology.md)、[选型](../references/source-selection.md) | 版本和组合检查、原始证据、回执复算、授权独立 |
| 117–126 | [基准](../references/visual-delivery.md) | 原构建、来源、六种视角、冻结配置和可恢复基准 |
| 127–157 | [回放](../references/automation.md)、[Unity](../references/unity6.md)、[Three.js](../references/three.md)、[Blender](../references/verification.md) | 真实输入、旧档、跨区、失败修复及首版限制 |
| 158–187 | [材质](../references/pbr-materials.md)、[准入](../references/technology.md) | 保护有意光泽、反射、移动证据和后备画质 |
| 188–208 | [视觉分层](../references/production.md)、[记录](../references/visual-delivery.md) | 00 与 01–12 拆层，六种技术状态与验收分开 |
| 209–233 | [预算](../references/visual-delivery.md)、[复测](../references/automation.md) | 渲染选项、目标机、P95 上限与噪声归因 |
| 234–237 | [交互](../references/visual-delivery.md) | 误触、辅助功能、峰终体验和连续操作 |
| 238–262 | [接触](../references/contact.md)、[证据](../references/continuity.md) | 五组对照、独立坐标、滑移与缺样、运行时绑定 |
| 263–276 | [画风与交互](../references/art-review.md) | 五种不一致、猫咪案例、匿名复核、主观结论的限制 |
| 277–282 | [项目学习](../references/project-lab.md)、[实验](../references/quality-lab.md) | 按需查证、十一项实验、限制变量和回退 |
| 283–299 | [盲审](../references/art-review.md)、[返修](../references/automation.md)、[问题记录](../references/visual-delivery.md) | 独立对照、P0 至 P3、失败留存及同条件复跑 |
| 300–306 | [交付](../references/visual-delivery.md)、[续做](../references/continuity.md) | 十一项报告字段、人工签字、检查点并发保护及交付副本复跑 |

## 使用与恢复

- 维护者从仓根选测试。使用者按具体游戏的需要进入专项文档。个人扩展、账户偏好和全局 Hook 归各自环境。
- 只恢复原文时可从归档读取完整中文协议。恢复整个仓库时从上面的提交建立独立工作副本，先核对下游差异。
- [维护检查](maintenance.md)核对归档、区间、链接和关键标识。语义变更仍需逐项复审，特别是定性证据和人工决策。
