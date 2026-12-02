"""CLI 工具的统一契约。

规矩：每个业务工具必须同时实现两种输出格式——
- ``render()``：人类可读输出（通过 out 回调写出，不直接依赖任何 CLI 库）
- ``to_payload()``：机器可读 JSON 结构（结构契约由各工具自定义）

缺任何一个，实例化或注册时直接报错（ABC 抽象方法 + 注册校验双重保证）。
"""

import json
from abc import ABC, abstractmethod
from typing import Any, Callable

# out(text, fg=None, bold=False, err=False)；fg 用 "red"/"green"/"cyan" 等词，
# 由 CLI 层映射为具体颜色实现——工具模块因此不依赖 typer。
Writer = Callable[..., None]


class Tool(ABC):
    """工具基类：数据逻辑 + 两种输出格式，三件套缺一不可。"""

    name: str = ""
    description: str = ""  # 一句话用途，info 命令会展示

    def dump_json(self, payload: dict) -> str:
        """统一 JSON 序列化参数：UTF-8、缩进、保留非 ASCII 字符。"""
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @abstractmethod
    def to_payload(self, results: Any) -> dict:
        """结果 → 结构化 dict（机器可读格式的契约，每个工具自定义）。"""

    @abstractmethod
    def render(self, results: Any, out: Writer) -> None:
        """人类可读输出，全部经由 out 回调写出。"""


_TOOLS: dict[str, Tool] = {}


def register_tool(tool: Tool) -> None:
    """注册工具；不满足契约直接报错，fail-fast。"""
    if not isinstance(tool, Tool):
        raise TypeError(f"{tool!r} 不是 Tool 子类实例：工具必须继承 base.Tool")
    if not tool.name:
        raise ValueError(f"{tool.__class__.__name__} 未设置 name")
    if not callable(getattr(tool, "to_payload")) or not callable(getattr(tool, "render")):
        raise TypeError(
            f"工具 {tool.name} 必须同时实现两种输出格式：to_payload（JSON）与 render（人类可读）"
        )
    if tool.name in _TOOLS:
        raise ValueError(f"工具名重复注册：{tool.name}")
    _TOOLS[tool.name] = tool


def get_tool(name: str) -> Tool:
    try:
        return _TOOLS[name]
    except KeyError:
        raise KeyError(f"未注册的工具：{name}（已注册：{sorted(_TOOLS)}）") from None


def iter_tools() -> list[Tool]:
    """所有已注册工具，按名称排序（info 命令展示用）。"""
    return [_TOOLS[name] for name in sorted(_TOOLS)]
