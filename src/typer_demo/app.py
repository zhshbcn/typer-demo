"""typer-demo 的命令行界面：只负责参数定义与输出通道。

规矩（见 base.py 与 README 架构约定）：每个业务工具必须同时实现
render（人类可读）与 to_payload（JSON）两种输出格式，缺一注册时报错。
本文件不堆积任何具体工具的格式化逻辑。
"""

import sys

import typer

from typer_demo.base import get_tool, iter_tools
from typer_demo.weather import MissingKeyError  # noqa: F401  # 注册副作用 + 异常类型
from typer_demo import qrcode as _qrcode  # noqa: F401  # noqa 后续工具同理：import 即注册
from typer_demo import randdata as _randdata  # noqa: F401
from typer_demo import timestamp as _timestamp  # noqa: F401

__version__ = "0.2.0"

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
    if payload.get("failed", 0):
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
def timestamp(
    value: str = typer.Argument(None, help="Unix 时间戳（秒/毫秒自动识别）或时间字符串；留空显示当前时间"),
    tz: str = typer.Option(None, "--tz", help="目标时区，如 Asia/Shanghai / America/New_York"),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 输出"),
):
    """Unix 时间戳与人类时间互转、时区换算。"""
    tool = get_tool("timestamp")
    try:
        result = tool.run(value, tz)
    except ValueError as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    _emit(tool, result, json_output)


@app.command("qrcode")
def qrcode_cmd(
    text: str = typer.Argument(..., help="二维码内容（文本/URL）"),
    output: str = typer.Option(None, "--output", "-o", help="保存为 PNG 的路径；缺省时在终端打印 ASCII"),
    ecc: str = typer.Option("M", "--ecc", help="纠错级别 L/M/Q/H"),
    box_size: int = typer.Option(10, "--box-size", min=1, help="PNG 单元格像素"),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 输出（元数据，不含 ASCII 图）"),
):
    """生成二维码（PNG 文件或终端 ASCII）。"""
    tool = get_tool("qrcode")
    try:
        result = tool.run(text, output=output, ecc=ecc, box_size=box_size)
    except (ValueError, OSError) as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    _emit(tool, result, json_output)


@app.command()
def randdata(
    data_type: list[str] = typer.Option(
        ["phone"], "--type", "-T", help="数据类型，可重复或逗号分隔：phone/idcard/bankcard/name/all"
    ),
    count: int = typer.Option(5, "--count", "-n", min=1, max=1000, help="每种类型生成的条数"),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 输出"),
):
    """生成格式合法的测试数据（手机号/身份证/银行卡/中文姓名）。"""
    tool = get_tool("randdata")
    try:
        result = tool.run(data_type, count=count)
    except ValueError as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    _emit(tool, result, json_output)


@app.command()
def info():
    """显示程序信息。"""
    typer.secho(f"typer-demo v{__version__}", fg=typer.colors.GREEN, bold=True)
    typer.echo("基于 Typer 的命令行工具集（工具均可加 --json 供程序/skill 调用）")
    typer.echo("")
    typer.echo("命令：")
    for tool in iter_tools():
        typer.echo(f"  {tool.name:<10}  {tool.description}")
    typer.echo(f"  {'info':<10}  显示本信息")
    typer.echo("")
    typer.echo("环境要求：weather 需设置 AMAP_API_KEY 环境变量（或用 --key 传入）")


def main() -> None:
    # 冻结为 exe 后 PyInstaller 的 utf8 选项不生效，这里显式统一输出编码
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    app()
