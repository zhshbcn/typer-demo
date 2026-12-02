"""typer-demo 的命令行界面：只负责参数定义与结果展示。"""

import asyncio
import sys

import typer

from typer_demo.weather import (
    MissingKeyError,
    Weather,
    WeatherError,
    get_weathers,
)

__version__ = "0.1.0"

app = typer.Typer(help="typer-demo：一个简单的 Typer 示例程序（区县级实况天气查询）")


@app.command()
def weather(
    cities: list[str] = typer.Argument(
        ..., help="一个或多个地址（空格分隔，精确到区县），如：海淀区 浦东新区"
    ),
    timeout: float = typer.Option(15.0, "--timeout", "-t", help="请求超时秒数"),
    key: str = typer.Option(None, "--key", envvar="AMAP_API_KEY", help="高德 API key（默认读环境变量）"),
):
    """并发查询一个或多个地址的区县级实况天气（数据来源：高德地图）。"""
    try:
        results = asyncio.run(get_weathers(cities, timeout=timeout, key=key))
    except MissingKeyError as e:
        typer.secho(str(e), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    failed = 0
    for i, (addr, result) in enumerate(results):
        if i > 0:
            typer.echo("")
        if isinstance(result, WeatherError):
            typer.secho(f"[{addr}] {result}", fg=typer.colors.RED, err=True)
            failed += 1
            continue
        render_weather(result)

    if failed:
        raise typer.Exit(code=1)


def render_weather(data: Weather) -> None:
    typer.secho(f"{data.location} 实况天气", fg=typer.colors.CYAN, bold=True)
    typer.echo(f"  天气：{data.description}")
    typer.echo(f"  温度：{data.temperature}°C")
    typer.echo(f"  湿度：{data.humidity}%")
    typer.echo(f"  风向：{data.wind_direction}  风力：{data.wind_power} 级")
    typer.echo(f"  （数据发布于 {data.report_time}）")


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
