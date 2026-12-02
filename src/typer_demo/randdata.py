"""测试数据生成工具。

生成格式合法的测试数据：手机号（号段真实）、身份证（校验位正确）、
银行卡（Luhn 校验通过）、中文姓名。本地纯标准库实现。
"""

import random
import string
from calendar import monthrange
from typing import Any

from typer_demo.base import Tool, Writer, register_tool

# 常见在用手机号段
_PHONE_PREFIXES = [
    "130", "131", "132", "133", "134", "135", "136", "137", "138", "139",
    "150", "151", "152", "153", "155", "156", "157", "158", "159",
    "166", "167", "170", "171", "172", "173", "175", "176", "177", "178",
    "180", "181", "182", "183", "184", "185", "186", "187", "188", "189",
    "191", "193", "195", "196", "197", "198", "199",
]

# 真实行政区划代码（市辖区级，用于身份证前 6 位）
_ID_AREA_CODES = [
    "110101", "110105", "110108", "310101", "310104", "310115",
    "440103", "440304", "440106", "330102", "330106",
    "510104", "510107", "420102",
]

_ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
_ID_CHECK_CHARS = "10X98765432"

_SURNAMES = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董潘袁蔡蒋余杜叶程魏苏吕丁任卢姚钟姜崔谭陆范汪廖石金韦贾夏方邹熊白孟秦邱侯江尹薛闫段雷龙黎史陶贺毛郝顾龚邵万钱严覃武戴莫孔向汤"
_GIVEN_CHARS = "伟芳娜秀敏静丽强磊军洋勇艳杰娟涛明超霞平刚华玉兰春梅晓东浩宇欣怡子轩雨泽诗文博晨昊天翔睿曦月涵梓萱思远佳琪建国志强国庆利民安邦"

_BANK_PREFIXES = ["6217", "6222", "6236", "6216", "6259", "6280"]

_TYPES = ("phone", "idcard", "bankcard", "name")


def _gen_phone() -> str:
    return random.choice(_PHONE_PREFIXES) + "".join(
        random.choices(string.digits, k=8)
    )


def _gen_idcard() -> str:
    area = random.choice(_ID_AREA_CODES)
    year = random.randint(1965, 2005)
    month = random.randint(1, 12)
    day = random.randint(1, monthrange(year, month)[1])
    seq = f"{random.randint(0, 999):03d}"
    body = f"{area}{year}{month:02d}{day:02d}{seq}"
    checksum = sum(int(ch) * w for ch, w in zip(body, _ID_WEIGHTS))
    return body + _ID_CHECK_CHARS[checksum % 11]


def _gen_bankcard() -> str:
    prefix = random.choice(_BANK_PREFIXES)
    length = random.choice([16, 19])
    body = prefix + "".join(random.choices(string.digits, k=length - len(prefix) - 1))
    # Luhn 校验位：从右起对 body 隔位加倍
    total = 0
    for i, ch in enumerate(reversed(body)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return body + str((10 - total % 10) % 10)


def _gen_name() -> str:
    surname = random.choice(_SURNAMES)
    given = "".join(random.choices(_GIVEN_CHARS, k=random.choice([1, 2, 2])))
    return surname + given


_GENERATORS = {
    "phone": _gen_phone,
    "idcard": _gen_idcard,
    "bankcard": _gen_bankcard,
    "name": _gen_name,
}


class RanddataTool(Tool):
    """测试数据生成工具：手机号 / 身份证 / 银行卡 / 中文姓名。"""

    name = "randdata"
    description = "生成测试数据：手机号/身份证/银行卡/中文姓名"

    def run(self, types: list[str], count: int = 5) -> dict:
        selected: list[str] = []
        for item in types:
            for part in item.split(","):
                part = part.strip().lower()
                if part == "all":
                    selected.extend(_TYPES)
                elif part in _TYPES:
                    selected.append(part)
                else:
                    raise ValueError(
                        f"未知数据类型：{part}（支持：{'/'.join(_TYPES)}/all）"
                    )
        if not selected:
            raise ValueError("至少选择一种数据类型")
        data = {t: [_GENERATORS[t]() for _ in range(count)] for t in dict.fromkeys(selected)}
        return {"types": list(data), "count": count, "data": data, "failed": 0}

    def to_payload(self, results: Any) -> dict:
        return results

    def render(self, results: Any, out: Writer) -> None:
        out(f"生成 {results['count']} 条 × {len(results['types'])} 种类型：", bold=True)
        for t, values in results["data"].items():
            out(f"  [{t}]")
            for i, v in enumerate(values, 1):
                out(f"    {i:>3}. {v}")


register_tool(RanddataTool())
