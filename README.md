# typer-demo

一个用 [Typer](https://typer.tiangolo.com/) 构建的 Windows 命令行工具集，按 `base.Tool` 契约组织，每个工具同时提供人类可读与 `--json` 两种输出，可用 PyInstaller 打包成单文件 exe。

## 功能

| 命令 | 说明 | 依赖 |
| --- | --- | --- |
| `timestamp` | Unix 时间戳 ↔ 人类时间互转、时区换算（秒/毫秒自动识别） | 标准库 |
| `qrcode` | 生成二维码（PNG 文件或终端 ASCII） | qrcode / pillow |
| `randdata` | 生成测试数据：手机号（真实号段）/ 身份证（校验位正确）/ 银行卡（Luhn）/ 中文姓名 | 标准库 |
| `weather` | 并发查询一个或多个区县的实况天气（数据来源：[高德地图 API](https://lbs.amap.com/)） | httpx + 高德 key |
| `info` | 显示程序信息 | - |

所有工具都支持 `--json` 输出结构化数据（退出码 0=成功/1=失败），供脚本或 AI skill 解析。

## 环境要求

- [uv](https://docs.astral.sh/uv/)（Python 与依赖由它管理，见 `pyproject.toml`）
- 高德开放平台 API key（[免费申请](https://console.amap.com)，选择"Web 服务"类型）

## 快速开始

```bash
uv sync
uv run typer-demo --help
```

## 配置高德 API key

方式一（推荐，长期生效）：写入用户环境变量，然后**重开终端**：

```powershell
setx AMAP_API_KEY "你的key"
```

方式二（临时）：命令行 `--key` 参数直接传入。

## 使用示例

```bash
$ typer-demo weather 海淀区 浦东新区 天河区
海淀区 实况天气
  天气：阴
  温度：9°C
  湿度：48%
  风向：东北  风力：≤3 级
  （数据发布于 2026-12-02 14:34:06）

浦东新区 实况天气
  ...

天河区 实况天气
  ...

$ typer-demo info
typer-demo v0.1.0
基于 Typer 的命令行工具，查询高德区县级实况天气

命令：
  weather <地址...>  并发查询实况天气（如：weather 海淀区 浦东新区）
  info               显示本信息

环境要求：设置 AMAP_API_KEY 环境变量，或用 weather --key 传入高德 key
```

`weather` 支持精确到区县的多个地址（空格分隔，如 `weather 杭州市西湖区 浦东新区`），内部用 `asyncio` + `httpx.AsyncClient` 并发请求（并发上限 3，触发高德并发限制时自动退避重试）；单个地址失败不影响其他地址，任一失败时退出码为 1。

### 机器可读输出（供程序/skill 调用）

加 `--json` 参数输出结构化 JSON（无彩色格式，UTF-8），配合退出码（0=全部成功，1=任一失败）供脚本或其他工具解析：

```bash
$ typer-demo weather 海淀区 --json
{
  "total": 1,
  "failed": 0,
  "results": [
    { "address": "海淀区", "ok": true, "location": "海淀区", "description": "阴",
      "temperature": "9", "humidity": "49", "wind_direction": "东北",
      "wind_power": "≤3", "report_time": "2026-12-02 15:08:59" }
  ]
}
```

本仓库配套了一个 Claude Code 个人技能（`~/.claude/skills/weather-query/SKILL.md`），指导 AI 以 `--json` 模式调用此工具查询天气。

## 项目结构

```
src/typer_demo/
├── __init__.py   # 导出 app/main；同时作为 PyInstaller 打包入口
├── app.py        # CLI 层：命令定义与结果展示
└── weather.py    # 数据层：高德天气客户端（纯 httpx，可脱离 CLI 复用）
```

设计原则与架构约定（新增工具时必须遵守）：

- **每个业务工具 = 一个模块**（如 `weather.py`），继承 `base.Tool` 并调用 `register_tool()` 注册
- **每个工具必须同时实现两种输出格式**：`render()`（人类可读）与 `to_payload()`（JSON）——缺任何一个，实例化或注册时直接报错（ABC 抽象方法 + 注册校验双重保证）
- `app.py` 只做参数定义与输出通道分发，禁止堆积具体工具的格式化逻辑
- 工具模块不 `import typer`：人类可读输出通过 `out` 回调写出，颜色用 `"red"`/`"cyan"` 等词面值由 CLI 层映射
- `info` 为框架元命令，不适用双格式约定

## 打包 exe

```powershell
.\build.ps1
```

一键脚本（`build.ps1`）会依次：前置检查 → `uv sync` 同步依赖 → PyInstaller 打包 → 冒烟测试（exe 可运行、`--help` 里命令说明完整）→ 清理中间产物（`build\` 与 `.spec` 仅在成功后删除，失败时保留便于排查）→ 报告体积。产物为 `dist/typer-demo.exe`（单文件，约 16MB，需 HTTPS 所以保留 SSL）。

优化项：

- 排除用不到的标准库模块（unittest、curses、multiprocessing 等）
- [UPX](https://upx.github.io/) 二进制压缩（便携版已放在 `tools/upx/`，缺失时自动跳过并警告）

注意的坑（脚本已规避，改动时留意）：

- **不要加 `--optimize 2`**：它会从字节码剥掉 docstring，而 Typer 的命令帮助文本正来自 docstring，会导致 `--help` 里 Commands 面板没有说明（脚本的冒烟测试会拦截这种回归）
- `.ps1` 必须保存为 **UTF-8 with BOM**：Windows PowerShell 5.1 对无 BOM 文件按 ANSI 解析，中文会直接变语法错误
- PyInstaller 入口文件必须保留 `if __name__ == "__main__":` 直接调用，否则 exe 会静默退出
- PyInstaller 的 `--python-option utf8` 实测不生效，输出编码统一在 `main()` 里用 `sys.stdout.reconfigure(encoding="utf-8")` 处理

## 已知限制

- 高德对解析不了的地址会做模糊匹配，乱输入偶尔会被解析到真实地名（如"不存在XYZ"→ 正镶白旗）
- key 请勿提交进 git 仓库；泄露可在高德控制台重置
