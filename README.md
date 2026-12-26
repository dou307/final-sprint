# 2026–2027 秋冬期末冲刺总控台

面向 2026-12-27 ～ 2027-01-15（20 天、6 门统考）的交互式期末备考指挥中心。

- **线上入口**：<https://dou307.github.io/final-sprint/>（已预配 `wrangler.jsonc`，支持一键关联 Cloudflare 自定义域名 `finals.yuhaodou307.cv`）
- **跨端进度同步**：在「同步与日历」连接 GitHub 私有仓库（默认 `dou307/final-sprint-progress`），手机与电脑自动合并任务勾选、顺延记录、番茄专注时长与每日复盘。
- **本机伴随服务**：运行于 `http://127.0.0.1:8768`（与既有练习站 `8765/8766/8767` 隔离），开启后无论访问本地页还是线上页，均可一键打开白名单内的本机 PDF/PPTX/Obsidian 笔记、内联速览 Markdown，并仅在本机显示私密考场座位信息与下载含考场座位的 `.ics` 日历。

## 核心能力

- **今日执行驾驶舱**：按 `上午（硬核攻坚）/ 下午（主线突破）/ 晚间（刷题保温）` 三段展示当日具体任务、预计工时与一键动作芯片（直达三大练习站具体章节、智云精确时间戳回放、本机精编资料）。
- **防拖延与弹性调度**：未完成任务支持一键「顺延明日」或移入「机动池」；支持随时增删自定义任务（如 12-28/29 复习课划纲增补、12-31 对齐队友后弹性调整项目占位）；内置可绑定任务的番茄专注计时器与每日复盘备忘。
- **20 天全景与六科弹药库**：实时统考倒计时、硬 DDL 与末次复习课追更雷达、分科进度仪与考场红线收纳。
- **系统日历（`.ics`）**：内置 RFC 5545 日历导出（硬节点 + 每日三段主节奏开干提醒，不刷屏）。

## 本机启动与静默自启

在仓库根目录运行 PowerShell：

```powershell
# 前台启动（自动构建并跑隐私门禁校验）
.\scripts\start.ps1 -Rebuild -Open

# 配置 Windows 登录静默自启并立即后台启动（推荐）
.\scripts\install-autostart.ps1

# 取消自启并停止本仓库后台服务
.\scripts\uninstall-autostart.ps1
```

## 隐私与安全边界

- 所有个人学号、姓名、精确教室与座位号、本机绝对文件路径与私密日历均隔离在被 `.gitignore` 忽略的 `local/` 目录下，绝不进入公开仓库或 `dist/`。
- `scripts/build.py` 在每次构建时自动扫描全部公开产物，检出任何隐私词、本机绝对路径或访问令牌立即阻断构建。
- `scripts/serve.py` 仅监听 `127.0.0.1:8768`，强制校检 `Origin` 白名单与 `resourceId` 静态白名单，拒绝任意路径输入与跨站调用。

## 本地验证

```powershell
python -X utf8 scripts/build.py
python -X utf8 -m unittest discover -s tests -p "test_*.py" -v
node --test tests/state.test.cjs tests/sync.test.cjs
```
