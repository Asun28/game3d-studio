# Game Visual Quality Protocol 4.0 · 3D 游戏开发与可执行验收

本文件适用于所在游戏项目。遵守该项目已有的构建、安全、许可、存档和发布约束。沿用当前项目的引擎、画风、平台、操作方式和预算。不要把别的游戏的硬件、关卡数、渲染设置或发布方式带进来。

## 开工与续做

1. 先读用户当前任务、适用的 AGENTS.md、项目计划、最近检查点、源码差异和可运行版本。找不到上次进度时先从已有构建、记录和测试恢复，禁止另起一个无关原型。只要求研究时不改项目。
2. 完整游戏按轻量 AIDLC 推进。先打通控制、目标、失败、恢复和成功，再用低成本几何连接计划内所有区域，逐步接入系统、内容、美术、性能和精修。区域要有可达入口、有效行为、结果和恢复。只有地图轮廓、传送菜单或空地形不计为可玩。
3. 若任务仅限首页、标杆场景、单件资产、单关或排障，就守住该范围。原项目设有人工验收关口时，签字前不扩大生产。完整世界规划和未完成承诺继续保留。未经明确授权不发布、不外传、不触碰真实玩家存档。
4. 每张卡写明稳定 ID、需求、范围、依赖、玩家可观察结果、复现命令和回退版本。优先修复崩溃、数据丢失、输入、通路和阻碍游玩的性能问题。保持改动可回退，不覆盖无关修改。
5. 使用本地已安装且已授权的工具和当前包含的能力。禁止自动购买或消耗额外付费额度、付费 API、按量云构建、云渲染、付费资源或超额模式。费用不明的步骤保持待验，继续可离线执行的工作。禁止隐式上传私有场景、存档与截图。

使用 `$game3d-studio` 时，令 `S` 指向其 SKILL.md 同级的 `scripts` 目录绝对路径。文中的 references 和 assets 也相对于该 SKILL.md。脚本需 Python 3.10 及以上。下文命令在游戏根目录执行，替换为该项目的真实路径、测试名和已确认预算。Windows 可使用 `py -3`。优先复用等价的项目工具，不强制安装插件或同时启用三套工具。

## 外部技术选型和准入

需要补齐具体能力时，先读 `references/source-selection.md`。按项目需求选择引擎、材质、物理、场景、数字人或打包工具，不默认引入任何库。核对固定版本、许可（包括模型权重和资产）、依赖兼容性、安装脚本、网络及权限；隔离试验，不绕过 TLS、不自动下载安装、不消耗额外付费额度。以现有项目同路线、种子、机位、设备和预算比较，真实复测通过才接入；缺失证据标记 BLOCKED。复杂场景共享米制、坐标轴、资产 ID、锚点、材质槽、碰撞、LOD、来源及检验接口；分件建模、组装后独立评审、修复复测。外部演示不是本项目验收证据。固定工具链、源码提交、锁文件及模型/资产散列；只安装必要功能并逐项审查构建钩子、依赖、运行期网络和当前安全公告。模型采用非 pickle 数组、大小/路径限制及完整性校验；陌生 Blender 场景禁用自动脚本，检查链接文件与版本，不用旧编辑器覆盖原件。零已知漏洞不等于安全认证。未公开源码或缺目标验收的能力留在研究清单，不自动进入正式依赖。

## 先建立可恢复基准

按本次任务选择相关项目。首次构建缺少旧版时，先验证可运行通路并记录初始基准。

1. 读引擎、资源、输入和构建代码。记录平台、版本、CPU、GPU、内存、依赖和显示条件。保留旧构建、散列、实机或模拟器标记及恢复方法。
2. 修改前实际运行旧版，覆盖首页、进入、移动、核心交互、失败、恢复、成功与结算。保留原始截图、连续片段、计时和错误。将视觉、物理、操作、反馈、成就感、性能问题按 P0–P3 写入 quality/BASELINE.md。
3. 查实景、地形、道路、建筑、气候、光照、材质和运动参考，记录原始来源、修改与许可。按 VERIFIED、DERIVED、APPROXIMATE、FICTIONAL 区分数据。使用米、秒、角度与实际纹理尺度，禁止将估算写成实测。
4. 完整美术制作可在 docs 下维护 ART_DIRECTION、MATERIAL_GUIDE、LIGHTING_GUIDE、CAMERA_GUIDE、UI_DESIGN_SYSTEM、MOTION_GUIDE、PERFORMANCE_BUDGET、VISUAL_ACCEPTANCE、ASSET_LICENSES 九类记录。已有等价记录则复用。选择视觉母版，约定比例、细节密度、颜色、时间、光向和组件。
5. 固定 quality/config/benchmark-config.json。包含构建、项目固定种子或存档标识、视点、投影、时间、天气、物件、曝光、分辨率、预设、输入回放和时间戳。定义全景、主体、材质近景、跟随、逆光、高负载六种检查。未拍摄或只能裁切的视角明确标注。累计对比始终同机位。原版实跑与拆层的 00 底稿分别保存。

## 自动试玩和跨引擎验证

在第一份可运行构建中建立可重复测试。每次可玩改动先跑受影响路径、邻接路线、失败恢复、核心成功与相关存档。里程碑再从真实起点跑全部已承诺区域和有向路线，验证解锁、折返、跨区后果及退出重进。程序化世界记录种子和抽样边界。调试传送只用于定位。所有输入都需有动作前后可观察的断言，确认真实画面与状态一致。构建成功、静态截图、更新 HUD 都不能单独证明玩法有效。

| 适用路径 | 可执行检查 | 必须另验 |
| --- | --- | --- |
| Unity 6 | 依照 `references/unity6.md` 锁定编辑器、包和构建目标。EditMode 和 PlayMode 分开运行，指定必要测试全名，核对进程、日志及 NUnit XML。使用现有输入回放或输入测试设备，经真实输入绑定触发行为。 | 打包 Player 的输入、碰撞、载入、跨场景持久化、失败恢复和旧档兼容。若项目使用 Entities，检查重载后 ID 和所有权。编辑器通过不能代替实机。 |
| Blender | 用 `game3d.py inspect` 检查可信场景、单位、骨骼、贴图和动画。以 `render` 输出同机位关键帧，`review.py` 核对镜头与采样，`asset` 检查导出的 glTF/GLB。 | 在目标引擎重新导入，核对比例、轴向、材质、动作接触、碰撞、LOD 和显示效果。渲染耗时单列。 |
| Three.js | 依照 `references/three.md`，用已有 HUD 或仅供 QA 的 `assets/three-probe.js` 读取实际状态与渲染计数。按真实操作改写 `assets/three-suite.json`。使用真实按键、触控或指针、局部画面对照和独立计时用例。 | 离线单文件用 Playwright 与 Chromium。多文件或联网项目复用其测试服务器和浏览器套件。确认实际后端、资源释放、输入、重新加载与无探针的交付版。 |

按项目选用以下命令。不同轮次写入新目录。Unity 仅在已具备授权编辑器、缓存依赖及测试框架的隔离副本中运行。Blender 与浏览器仅打开可信本地内容。

```sh
python3 "$S/unity_tests.py" --editor "$UNITY" --project "$PROJECT" --source "$REV" --mode EditMode --expect "$EDIT_TEST" --out quality/edit01
python3 "$S/unity_tests.py" --editor "$UNITY" --project "$PROJECT" --source "$REV" --mode PlayMode --expect "$PLAY_TEST" --out quality/play01

python3 "$S/game3d.py" inspect "$SCENE" --out quality/inspect01
python3 "$S/game3d.py" render "$OLD_SCENE" --frame "$FRAME" --width "$WIDTH" --height "$HEIGHT" --spp "$SPP" --out quality/old01
python3 "$S/game3d.py" render "$SCENE" --frame "$FRAME" --width "$WIDTH" --height "$HEIGHT" --spp "$SPP" --out quality/new01
python3 "$S/review.py" quality/old01 quality/new01 --out quality/compare01.html

python3 "$S/verify.py" known-good.html --suite gameplay.json --record --out quality/ref
python3 "$S/verify.py" candidate.html --suite gameplay.json --against quality/ref --out quality/run01
```

仅对已审查的参考构建执行 `--record`。BASELINE 表示留档。首次没有可比版本时先做绝对检查，相对回归保持待验。只有 `run01` 确认 FAIL 且修复产生不同构建，才执行以下命令。

```sh
python3 "$S/verify.py" repaired.html --suite gameplay.json --against quality/ref --after quality/run01 --out quality/run02
```

## 逐层制作，每层可切换、可回退

完整视觉拆层任务中，同一配置先出 00，接着出 01–12。每级只开启下一组效果。支持单独禁用某项。涉及依赖时明确注明。保留截图、配置、实测成本、连续片段和判定。对照不允许换镜头、偷换天气、改构图或用不同采样冒充效果增益。若另出高规格母版，分开展示。

| 层 | 技术和检查 |
|---|---|
| 01 | 程序化噪声。按米设置宏观地貌、中观风化和微观颗粒，检查平铺、远处闪烁和物体落地。 |
| 02 | 法线、凹凸、位移。按距离选几何或法线，斜看凹槽和接缝，检查法线方向与 UV 拉伸。 |
| 03 | PBR。优先复用有许可的纹理，按镜头和设备选用源分辨率，记录传入尺寸与运行时降级。反照率按色彩空间解码，粗糙度、法线、高度和金属度按数据处理。验湿干、边缘与磨损。 |
| 04 | 局部 AO。查脚底、轮胎、地基、树根，避免重叠遮蔽和黑边。 |
| 05 | IBL 与间接光。核对天空、背光、窗内反弹与光源方向，不允许无来由的发光。 |
| 06 | 柔和阴影。验证半影、贴地、遮挡、漏光、锯齿及时间稳定性。 |
| 07 | 反射。说明光追、平面、探针或屏幕空间路径。查菲涅耳、粗糙度、遮挡和画面边缘。 |
| 08 | 动态水面。按米制波速和接触点传播，查法线、倒影、岸缘与尺度。 |
| 09 | 粒子。由速度、风、天气和接触材质驱动，查来源、生命周期、重力、穿透和透明绘制。 |
| 10 | 体积光。标明真实散射或近似，查遮挡、空气透视、泛白、噪点和拖影。 |
| 11 | 相机与运动模糊。沿用游戏投影和跟随方式，验证速度方向、快门、穿墙与舒适性。固定机位单独验证运动主体，UI 不参与模糊，提供减少动态效果。俯视与 2D 保留原有投影。 |
| 12 | 色彩。线性流程，固定曝光对照，Blender 对照可使用 AgX，记录与项目显示变换的差异。核对高光、黑位、肤色、字体和跨场景统一。 |

每层分别记录 IMPLEMENTED、PRE_RENDERED、APPROXIMATED、UNVERIFIED、UNSUPPORTED 或 NOT_APPLICABLE，并另列验证结论。不能把缓存底图算成实时光追，不能把色彩渐变算成全局光照，不能把放大图当原生采样。无法脱离主效果独立计时的分项写 N/A。

## 渲染和运行预算

- 沿用已确认的交付规格。以下为可选 Cycles 静帧方案。预览 4–32 spp，复核 64–128 spp。正式帧目标为原生 1920 × 1080 或更高，Cycles 每像素 256 次采样，关闭提前停止，线性 EXR 加反照率和法线，经 Intel OIDN 后以 AgX 输出 16 位 PNG。保存工程配置和完整日志，实际偏差必须报告。
- 每个目标设备单独约定帧时间、输入、内存和加载预算。60 Hz 每帧约 16.67 ms，30 Hz 约 33.33 ms。这只是换算。未约定阈值时报告实测值并注明建议值，不能判定达标。
- 截图、录屏、深度分析、并行构建与计时分开。普通和最繁忙路线分别跑，记录实际移动和关卡进展。若项目没有采样方案，可提议同设备、同尺寸、同预设冷启动三次，预热 30 秒，固定输入实测 60 秒，重复三轮。报告 CPU、GPU、内存、显存、绘制调用、三角形、纹理、冷启动、输入、P50/P95/P99/最大帧间隔、1% low 和原始序列。说明计算口径，无法读取填 N/A。回调间隔和输入到回调不能冒充显示器帧时间或输入到光子。注明软件模拟、并行负载及分辨率变化。
- 先定位成本，再考虑 LOD、裁剪、实例化、图集、压缩、Mipmaps、分辨率、对象池、预热和缓存。用同一基准复核收益和代价。

已有原生遥测优先。Unity 6 缺数据时可在临时开发构建接入 `assets/UnityFrameProbe.cs`，记录预热后连续的 LateUpdate 墙钟间隔。计数窗口与固定时长分开报告。每个构建在独立目录保存原始 CSV 与填写好的 `assets/frame-profile.json` 副本，确认同硬件、驱动、分辨率、画质、时钟、输入、预热和阈值。下例用三轮固定数量采样。

```sh
python3 "$S/frames.py" --workload csv --count "$COUNT" --p95-ms "$P95" --profile known/profile.json --out known/frames.json known/a.csv known/b.csv known/c.csv
python3 "$S/frames.py" --workload csv --count "$COUNT" --p95-ms "$P95" --profile current/profile.json --against known/frames.json --out current/frames.json current/a.csv current/b.csv current/c.csv
```

每轮 P95 检查绝对上限，另比较各轮 P95 的中位数相对基准增幅。保留 P50、P99、最大值和长帧记录。超限为 FAIL，条件不匹配、证据不完整、被打断或未获目标设备时，相应验收为 BLOCKED。软件渲染、编辑器、模拟器和其他 GPU 只代表其实际环境。诊断通过不等于交付版达标。

归因前先用同一构建独立复跑，按事先确定的容差检查测量噪声。下例要求套件含计时用例，每组至少两轮。原生数据可将两个目录替换为独立基准和对照的带配置帧时间报告路径。

```sh
python3 "$S/verify.py" known-good.html --suite gameplay.json --against quality/ref --out quality/control
python3 "$S/repeatability.py" quality/ref quality/control --max-noise-pct "$NOISE" --out quality/noise.json
```

对照组以相同构建再次采集。两组中任何一轮 P95 相对参考组 P95 中位数的绝对偏差超过容差，即记 NOISY。此时保留超预算记录，性能归因待验。检查并行负载、预热、热状态和路线，改采样方案时保留旧记录并重测所有版本。即使 P95 达标，也要检查 P99、最大间隔及卡顿次数。性能验收附上 timing_control，功能证据单独保存。

## 操作和观感

常用动作优先，渐进披露，移除多余确认。按共同区域组织提示，减少并列决策，遵循 Fitts 定律设触控尺寸。明确操作、后果、奖励和恢复。首次无攻略跑通，检查峰值与结尾、音效、静音、暂停、误触、撤回、横竖屏、字体放大及减少动态效果。禁止为动画阻塞高频输入。

## 独立美术审查与回归

依次做基准、完整通路、比例构图、材质、光影、环境物理、镜头音效、操作、性能、独立复审、交付回归。每轮先运行并捕获，再观察、定位、修改、同条件重跑、比较、验收或回退。检查全景及 100% 和 200% 局部。静图外还需复看连续运动。多次无改善时换方法并保留失败证据。问题记录包含编号、等级、位置或时码、观察证据、根因、修改文件、前后图、性能变化和结论。

初稿完成后交给未参与制作的新评审，仅提供构建和必要的验收背景。覆盖美术、技术美术、摄影、交互、性能、首次玩家。P0 阻断、P1 明显影响体验、P2 局部问题、P3 建议。先修复 P0/P1 再独立复核。明确人工、AI 和自动化各自承担的工作，禁止虚构试玩或通过情况。

对照时传给独立评审的只有 `packet/`，不得附源码修改、前后标签、预期结果和已有评分。Blender 使用成对渲染目录，网页使用匹配的成功用例目录，原生截图使用同尺寸文件加 `--build "$BUILD"`。涉及运动时加 `--clips old.mp4 new.mp4` 并按正常速度看完整片段。静帧不能证明动作自然。按 `brief.json` 的 response 格式写独立意见，指出具体部位或时码、严重性、可见后果和未覆盖范围。

```sh
python3 "$S/art_review.py" prepare quality/old01 quality/new01 --author "$AUTHOR" --task "$PLAYER_TASK" --out quality/art01
python3 "$S/art_review.py" check quality/art01 --response quality/art01/response.json --out quality/art01/receipt.json
```

检查结果 CLEAR 只表示本次独立意见未指出候选版本的 P0/P1。P0/P1 必须修复后重新采集并独立复审。缺少独立评审时保留 BLOCKED，不得由实现者冒充。无对照的首版可做独立单版审查并声明限制。AI 评审不能更改人工签字状态。

失败时保存首个异常步骤、期望值、实际值、时码、日志和旧版证据。授权范围内修复源码，按相同套件与阈值重跑失败路径、邻接路线及原先通过的关键功能。禁止覆盖基准、放宽门槛、删用例或只挑成功轮次。测试本身有错时记录原因、另存版本并重跑两版。只读任务保留失败与建议，不改源码。

## 交付与复验

按任务范围和项目惯例使用 quality 下的 baseline、config、references、screenshots 或 stills、videos、performance、reviews、logs、final。按适用范围保存源码、离线包、可编辑场景、旧版对照、每层对照、逐层演示、实际运行片段、渲染图、性能原始数据、独立意见及复现命令。实际执行捕获、分层、比较、性能、回归、报告与交付验证入口。汇总机器报告时复用项目格式，缺少格式时使用 quality-report.json，包含 build_id、engine、platform、device、resolution、random_seed、stages、performance、regressions、verification、human_approval。分层记录技术状态、文件、时长、差异与局限。验证配置对应关系、资源与校验值、解码、非空、预期差异、shader、运行时错误、可玩性和性能预算。像素差不能证明质量。预设人工通过值始终为 false，只有真人明确签字可另行更新。

沿用项目跟踪器。缺少时按 `references/continuity.md` 使用 `scripts/world.py` 的 next 和 save 维护计划、检查点、可玩区域和路线覆盖。将本轮实际生成的 verified_suite、art_review、frame_run、timing_control、editor_runs 记录按需绑定到对应源码和构建。保留失败记录，证据失效时重新打开相关检查。跨会话保存可恢复版本、条件、复现命令、未验证项、风险和下一步，避免把临时目录当持久存储。

最终从交付副本重跑。报告真实改善、遗留问题、实测设备、区域与路线覆盖及下一步。分别说明可运行、证据完整、性能达标、独立复审和真人签字的状态。缺证据保持待验。
