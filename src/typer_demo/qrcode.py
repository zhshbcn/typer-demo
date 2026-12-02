"""二维码生成工具。

生成 PNG 文件或终端 ASCII 渲染（解码需要 zbar/opencv 等原生依赖，
PyInstaller 打包代价大，暂不支持）。
"""

import io
from typing import Any

import qrcode
from qrcode import constants as qr_constants

from typer_demo.base import Tool, Writer, register_tool

_ECC_LEVELS = {"L": qr_constants.ERROR_CORRECT_L, "M": qr_constants.ERROR_CORRECT_M,
               "Q": qr_constants.ERROR_CORRECT_Q, "H": qr_constants.ERROR_CORRECT_H}


class QrcodeTool(Tool):
    """二维码生成工具：文本/URL → PNG 或终端 ASCII。"""

    name = "qrcode"
    description = "生成二维码（PNG 文件或终端 ASCII）"

    def run(self, text: str, output: str | None = None, ecc: str = "M",
            box_size: int = 10, border: int = 4) -> dict:
        level = ecc.upper()
        if level not in _ECC_LEVELS:
            raise ValueError(f"纠错级别只支持 L/M/Q/H，得到：{ecc}")
        qr = qrcode.QRCode(
            error_correction=_ECC_LEVELS[level], box_size=box_size, border=border
        )
        qr.add_data(text)
        qr.make(fit=True)
        if output:
            qr.make_image(fill_color="black", back_color="white").save(output)
        return {"qr": qr, "text": text, "output": output, "ecc": level, "failed": 0}

    def to_payload(self, results: Any) -> dict:
        qr = results["qr"]
        return {
            "text": results["text"],
            "output": results["output"] or "<终端 ASCII>",
            "ecc": results["ecc"],
            "version": qr.version,
            "modules": qr.modules_count,
            "failed": 0,
        }

    def render(self, results: Any, out: Writer) -> None:
        qr = results["qr"]
        if results["output"]:
            out(f"二维码已保存：{results['output']}", fg="green", bold=True)
            out(f"  内容：{results['text'][:50]}{'…' if len(results['text']) > 50 else ''}")
            out(f"  版本：{qr.version}（{qr.modules_count}×{qr.modules_count} 模块），纠错级别 {results['ecc']}")
        else:
            out(f"内容：{results['text']}", bold=True)
            buffer = io.StringIO()
            qr.print_ascii(out=buffer, invert=True)
            for line in buffer.getvalue().splitlines():
                out(line)


register_tool(QrcodeTool())
