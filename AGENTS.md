# game3d-studio 仓库维护

这里维护可复用的游戏开发 Skill、验证工具和样例。
本页的路径与命令均从工具仓根目录解析。
游戏任务从 `SKILL.md` 进入，计划、存档和证据归下游游戏项目。

## 两项需要判断的边界

- 保持引擎独立和旧计划兼容。改变默认依赖或证据契约前先确认影响，避免旧项目失去续做能力。
- 独立首玩交给未接触解法的参与者。知情后的重试另记，因为提示会改变首次选择。

## 从变更找到入口

- 任务触发和工作流看 `SKILL.md`，展示信息与默认提示看 `agents/openai.yaml`。
- 计划结构看 `assets/plan.json`，设计卡看 `assets/design-card.json`。
- 续做、写入冲突与证据失效看 `references/continuity.md` 和 `scripts/world.py`。
- 技术选型看 `references/source-selection.md`，准入条件看 `references/technology.md`。
- 检查器入口在 `scripts/technology.cjs`，组合决策在 `scripts/inspector/engine.cjs`。
- 首玩看 `references/play-direction.md`，动机与留存看 `references/player-motivation.md`。
- 玩法系统看 `references/play-systems.md`，世界与视觉分层看 `references/production.md`。
- 原型、资产迭代、难度和终点验证看 `references/playable-iteration.md`。
- 自动回放和性能对照看 `references/automation.md`。
- 引擎接入按需读 `references/unity6.md` 或 `references/three.md`。
- Blender 取证看 `references/verification.md`，接触测量看 `references/contact.md`。
- 材质看 `references/pbr-materials.md`，独立美术复审看 `references/art-review.md`。
- 专项实验看 `references/quality-lab.md`，外部实现调研看 `references/project-lab.md`。
- 视觉基准、分层记录和交付报告看 `references/visual-delivery.md`。
- 仓库维护检查与适用范围看 `docs/maintenance.md`，旧规则去向见 `docs/migration.md`。

## 跨模块契约

`scripts/world.py` 按卡片声明核对专项证据，保留未声明这些字段的旧卡读取路径。
technology 触发技术准入，contact_sha256 绑定接触方案，blind_play 绑定首玩预测。
finish_route 只在声明的离线 HTML 卡上要求同轮轨迹、独立结果与 verified_suite 回执。
recommend 用于筛选，adopt 的回执只证明技术条件，接入授权由项目方决定。
样例数据用于复现工具行为。游戏验收绑定实际源码、构建和运行条件。

## 本仓自测

使用 Python 3.10+。技术准入测试和包含它的全套测试还需要 Node.js 22+。
仓库规则与 Hook 自测使用 `python3 -B tools/check.py --policy-only`。
按改动选择下列单项测试。

```sh
python3 -B scripts/test_world_guards.py
python3 -B scripts/test_finish_route.py
python3 -B scripts/test_technology.py
python3 -B scripts/test_first_play.py
python3 -B scripts/test_retention.py
python3 -B scripts/test_contact.py
python3 -B scripts/test_pbr_audit.py
python3 -B scripts/test_tuning.py
python3 -B scripts/test_probes.py
```

修改验证工具后，在普通模式和两种优化模式下运行全套测试。

```sh
python3 -B -m unittest discover -s scripts -p 'test_*.py'
python3 -B -O -m unittest discover -s scripts -p 'test_*.py'
python3 -B -OO -m unittest discover -s scripts -p 'test_*.py'
```

可选浏览器测试使用 Playwright 和 GAME3D_CHROME，Blender 测试使用 GAME3D_BLENDER。
两个环境变量均指向可信的本地可执行文件。跳过项单列，实机结果另报。
