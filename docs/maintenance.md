# 维护与验证

在克隆的工具仓根目录使用 Python 3.10+，完整技术准入套件另需 Node.js 22+。仓内自测使用合成数据和临时目录，无需下游游戏、账户、私人扩展或全局配置。

```sh
python3 -B tools/check.py --policy-only
python3 -B tools/check.py
```

第一条检查[导航](../AGENTS.md)、[原文迁移](migration.md)、文件路径、静态规则和三个项目 Hook 的协议。第二条再运行 scripts 下所有测试的普通、-O、-OO 三种模式。缺少可选的 Chromium 或 Blender 时逐项记录跳过。需要完整设备覆盖时，在具备 Playwright 的环境中设置 GAME3D_CHROME 和 GAME3D_BLENDER，并给第二条命令加 --strict。跳过的设备测试会使严格模式失败。

## 操作前检查

[共享实现](../tools/guard.py)在本仓处理 Codex、Claude Code 和 Antigravity 的 PreToolUse 事件。客户端入口分别在 .codex/hooks.json、.claude/settings.json 和 .agents/hooks.json。按客户端要求审阅项目及 Hook 后才会生效。只使用仓内脚本与标准库。建议在可信克隆中打开，换分支后重新检查来源。

- Git 更新使用正常验证和快进推送。遇到分叉先核对两端历史。只读命令、提交说明、普通推送和检查文件内容可继续。
- 清理由启动方持有的子进程句柄完成。本仓的回归运行器为每个测试子进程设置超时并等待退出。直接按名称、PID 或进程组终止的命令会被拒绝。读取进程状态不受影响。
- 依赖锁文件和 generated 目录由相应工具产出。仓库当前没有登记为交付物的这类文件。引入首个此类产物时，应同时提交受审的生成器、确定性输入和重生成比对测试。此时才调整检查范围。运行时的 .checkpoint.lock 是写入互斥目录，由 world.py 管理。
- 规则仅判断支持的操作和可见参数。正常事件返回空对象，保留客户端原有审批。拒绝时只输出固定原因。故障样本仅作为数据传给解析器。

## 覆盖范围

Hook 负责直接编辑、补丁、常规 Git 与写文件命令。复杂脚本、动态拼接的命令、未接入的客户端、后台任务、直接 API 操作和可修改的仓内 Hook 都需要额外的执行隔离。客户端可能跳过未信任、超时或无法启动的 Hook。仓内检查不能证明远端已启用合并限制，也不能从提交内容追溯本地是否曾跳过 Git 钩子。

在新克隆或清洁 CI 工作区运行完整检查。对受控路径的版本库检查与操作前过滤独立，仓库当前拒绝引入未登记的锁文件和生成文件。浏览器探针和 Blender 接触测试衡量工具能力，实际游戏验收仍按各自项目的预算和场景进行。

## 复核范围

三个入口都需要可信的 Python 3.10+。Codex 与 Antigravity 从克隆根目录定位脚本，Claude Code 使用客户端提供的 CLAUDE_PROJECT_DIR。建议在仓根启动，Windows 上先核对 Python 启动器和实际 Shell。安装为下游 Skill 时只取 SKILL.md、agents/、assets/、references/ 和 scripts/。项目维护用的隐藏配置目录留在工具仓。

tools/cases.jsonl 每行依次记录样本名、期望拒绝与否、工具名、参数、客户端及模拟工作目录。tools/test_policy.py 读取配置匹配器并验证 JSON 结果。文档中的危险命令、正常查询与试运行应和实际写入、终止、绕过检查分开判断。测试数据本身不会作为命令运行。

CI 入口为 `python3 -B tools/check.py`。本仓自测独立检查 Git 已登记和未忽略的新路径。需要合并限制时由仓库所有者另行配置。该检查没有发布、分支更新或授权能力。

## 跨平台复测

普通 CI 继续使用已安装的工具。需要验证客户端更新时，可在公开仓库手动运行 [Studio platform validation](../.github/workflows/studio-platform.yml)。
它从官方分发渠道下载测试依赖，在一次性标准 Windows Server 2025 和 Ubuntu 24.04 运行器使用只读检出。客户端测试只向回环地址请求固定工具调用，使用临时目录和模拟凭据。

- `python3 -B tools/platform_smoke.py hooks` 用系统 Shell 启动三个项目入口，核对中文和空格路径、子目录、正常与拒绝结果及脚本缺失。Windows 复测环境包含 Git Bash、PowerShell 7、cmd.exe、Git、python3 和 py。Codex 也支持没有 py 时使用 python。
- `python3 -B tools/platform_smoke.py browser` 需要 Playwright 及其 Chromium。普通、-O、-OO 模式分别运行正常移动、画面冻结和控制台报错，跳过任一项都会失败。
- [客户端测试](../tools/client_smoke.py)在空仓核对项目配置和脚本的摘要。更新这些文件后需复核内容，再更新测试中对应的 SHA-256。Codex 的项目与 Hook 信任记录仅写入一次性测试目录。实际克隆的信任状态由用户在客户端独立审阅。
- 每个客户端检查一次读取、一次重定向到 generated 和一次直接编辑 yarn.lock。两种写入都要收到本仓拒绝原因，并检查磁盘。Codex 使用项目 Hook 完成事件，Claude Code 核对事件与实际读取标记。Antigravity 的两项写入使用原脚本，读取在临时副本记录返回值。
- Hook 返回空对象表示交给客户端继续审批。日志中的 READ_EXECUTED 单独表示是否读到标记。客户端权限或沙箱仍可能阻止实际读取。

Codex 和 Claude Code 的同步入口声明了 onFailure 为 block，依赖客户端版本支持。
Antigravity 入口在脚本启动失败时输出明确拒绝。超时、客户端未加载 Hook 或没有可用的 Shell 仍需单独处理。
这些测试覆盖指定 CLI 和运行器，不代表桌面应用、个人电脑或其他版本已加载项目配置。
