# typer-demo

一个用 [Typer](https://typer.tiangolo.com/) 构建的 Python 命令行程序，并发查询高德区县级实况天气，并演示用 PyInstaller 打包成 Windows exe。

## 功能

| 命令 | 说明 |
| --- | --- |
| `weather` | 并发查询一个或多个区县的实况天气（数据来源：[高德地图 API](https://lbs.amap.com/)） |
| `info` | 显示程序信息 |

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

## 项目结构

```
src/typer_demo/
├── __init__.py   # 导出 app/main；同时作为 PyInstaller 打包入口
├── app.py        # CLI 层：命令定义与结果展示
└── weather.py    # 数据层：高德天气客户端（纯 httpx，可脱离 CLI 复用）
```

设计原则：`weather.py` 不感知 CLI 的存在（输入函数参数、输出 dataclass、失败抛异常），展示与数据分离。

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
