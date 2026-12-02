"""typer-demo 的命令行界面：只负责参数定义与输出通道。

规矩（见 base.py 与 README 架构约定）：每个业务工具必须同时实现
render（人类可读）与 to_payload（JSON）两种输出格式，缺一注册时报错。
本文件不堆积任何具体工具的格式化逻辑。
"""

import sys

import typer

from typer_demo.base import get_tool
from typer_demo.weather import MissingKeyError  # noqa: F401  # 注册副作用 + 异常类型

__version__ = "0.1.0"

app = typer.Typer(help="typer-demo：一个简单的 Typer 示例程序（区县级实况天气查询）")

_COLORS = {"red": typer.colors.RED, "green": typer.colors.GREEN, "cyan": typer.colors.CYAN}


def _typer_out(text: str, fg: str | None = None, bold: bool = False, err: bool = False) -> None:
    """base.Writer 的 typer 实现：把颜色词映射为 typer 颜色。"""
    typer.secho(text, fg=_COLORS.get(fg), bold=bold, err=err)


def _emit(tool, results, json_output: bool) -> None:
    """统一输出：两种格式二选一，失败计数决定退出码（对所有工具通用）。"""
    payload = tool.to_payload(results)
    if json_output:
        typer.echo(tool.dump_json(payload))
    else:
        tool.render(results, out=_typer_out)
    if payload["failed"]:
        raise typer.Exit(code=1)


@app.command()
def weather(
    cities: list[str] = typer.Argument(
        ..., help="一个或多个地址（空格分隔，精确到区县），如：海淀区 浦东新区"
    ),
    timeout: float = typer.Option(15.0, "--timeout", "-t", help="请求超时秒数"),
    key: str = typer.Option(None, "--key", envvar="AMAP_API_KEY", help="高德 API key（默认读环境变量）"),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 输出（供程序/skill 解析，无彩色格式）"),
):
    """并发查询一个或多个地址的区县级实况天气（数据来源：高德地图）。"""
    tool = get_tool("weather")
    try:
        results = tool.run(cities, timeout=timeout, key=key)
    except MissingKeyError as e:
        if json_output:
            typer.echo(tool.dump_json({"error": str(e)}))
        else:
            typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    _emit(tool, results, json_output)


@app.command()
def info():
    """显示程序信息。"""
    typer.secho(f"typer-demo v{__version__}", fg=typer.colors.GREEN, bold=True)
    typer.echo("基于 Typer 的命令行工具，查询高德区县级实况天气")
    typer.echo("")
    typer.echo("命令：")
    typer.echo("  weather <地址...>  并发查询实况天气（如：weather 海淀区 浦东新区）")
    typer.echo("  info               显示本信息")
    typer.echo("")
    typer.echo("环境要求：设置 AMAP_API_KEY 环境变量，或用 weather --key 传入高德 key")


def main() -> None:
    # 冻结为 exe 后 PyInstaller 的 utf8 选项不生效，这里显式统一输出编码
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    app()
