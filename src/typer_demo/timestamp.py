"""Unix 时间戳与人类时间互转工具。

时间这种东西 LLM 心算不可靠，必须交给确定性的代码：本地纯标准库实现。
"""

from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from typer_demo.base import Tool, Writer, register_tool

_WEEKDAYS_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

_DATETIME_FORMATS = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%Y%m%d%H%M%S",
    "%Y%m%d",
]


def _parse_datetime(text: str) -> datetime:
    """尽力解析常见时间字符串；失败抛 ValueError。"""
    normalized = text.strip().replace("/", "-")
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        for fmt in _DATETIME_FORMATS:
            try:
                dt = datetime.strptime(normalized, fmt)
                break
            except ValueError:
                continue
        else:
            raise ValueError(
                f"无法识别的时间格式：{text}（支持 2026-12-02 15:30:00 / 2026-12-02 / Unix 时间戳）"
            )
    return dt  # naive 视为本地时间


def _resolve_tz(name: str | None):
    if not name:
        return datetime.now().astimezone().tzinfo
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        raise ValueError(f"未知时区：{name}（如 Asia/Shanghai、America/New_York）")


class TimestampTool(Tool):
    """时间戳转换工具：时间戳 → 时间、时间 → 时间戳、时区换算。"""

    name = "timestamp"
    description = "Unix 时间戳与人类时间互转、时区换算"

    def run(self, value: str | None = None, tz: str | None = None) -> dict:
        target = _resolve_tz(tz)
        now = datetime.now(timezone.utc)

        if value is None or not value.strip():
            mode = "now"
            dt_utc = now
        elif value.strip().lstrip("-").isdigit():
            mode = "from_unix"
            number = int(value.strip())
            seconds = number // 1000 if abs(number) >= 1e12 else number  # 毫秒自动识别
            dt_utc = datetime.fromtimestamp(seconds, tz=timezone.utc)
        else:
            mode = "from_datetime"
            dt_local = _parse_datetime(value)
            dt_utc = dt_local.astimezone().astimezone(timezone.utc)

        seconds = int(dt_utc.timestamp())
        local_dt = dt_utc.astimezone(target)
        return {
            "mode": mode,
            "input": value if value is not None else "(当前时间)",
            "tz": str(target),
            "unix_seconds": seconds,
            "unix_ms": seconds * 1000,
            "iso_utc": dt_utc.isoformat(timespec="seconds"),
            "iso_target": local_dt.isoformat(timespec="seconds"),
            "human": local_dt.strftime("%Y-%m-%d %H:%M:%S") + " " + _WEEKDAYS_CN[local_dt.weekday()],
            "failed": 0,
        }

    def to_payload(self, results: Any) -> dict:
        return results  # run 返回的即是最终结构

    def render(self, results: Any, out: Writer) -> None:
        out(f"模式：{results['mode']}    输入：{results['input']}", bold=True)
        out(f"  时间戳：{results['unix_seconds']} 秒 / {results['unix_ms']} 毫秒")
        out(f"  本地时间（{results['tz']}）：{results['human']}")
        out(f"  ISO（目标时区）：{results['iso_target']}")
        out(f"  ISO（UTC）：{results['iso_utc']}")


register_tool(TimestampTool())
