"""高德地图天气查询客户端。

流程：地址 → geocode/geo 拿 adcode → weather/weatherInfo 查实况。
只负责请求与数据解析，不做任何展示（不依赖 typer），
抛出的 WeatherError 系列由 CLI 层负责转换为用户提示。

支持并发批量查询：get_weathers() 基于 httpx.AsyncClient + asyncio，
用信号量限制并发数以照顾高德免费额度的 QPS 限制。
"""

import asyncio
import os
from dataclasses import dataclass

import httpx

AMAP_GEO_URL = "https://restapi.amap.com/v3/geocode/geo"
AMAP_WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"
AMAP_KEY_ENV = "AMAP_API_KEY"

MAX_CONCURRENCY = 3  # 并发上限：高德个人 key 有并发单元限制（超限报 CUQPS 错误）
QPS_RETRIES = 2  # 被限流时的重试次数


def _is_qps_limited(err: WeatherError) -> bool:
    return "CUQPS" in str(err)


class WeatherError(Exception):
    """天气查询失败（网络错误、API 错误、缺 key 等），message 面向最终用户。"""


def _is_qps_limited(err: WeatherError) -> bool:
    return "CUQPS" in str(err)


class MissingKeyError(WeatherError):
    """没有配置高德 API key。"""

    def __init__(self, env: str = AMAP_KEY_ENV):
        super().__init__(
            f"缺少高德 API key：请到 https://console.amap.com 免费申请后，"
            f"执行 setx {env} \"你的key\" 并重开终端，或用 --key 临时指定"
        )


class CityNotFoundError(WeatherError):
    """地理编码没有匹配的地址。"""

    def __init__(self, address: str):
        super().__init__(f"找不到地址：{address}")
        self.address = address


@dataclass
class Weather:
    """一次实况天气查询的结果。"""

    location: str  # 区县级地址，如 "北京市海淀区"
    description: str  # 天气现象，如 "多云"
    temperature: str  # 摄氏度
    humidity: str  # 百分比
    wind_direction: str  # 风向，如 "西北"
    wind_power: str  # 风力等级，如 "3"
    report_time: str  # 数据发布时间


def resolve_key(key: str | None = None) -> str:
    """key 的解析顺序：显式传入 > 环境变量。"""
    key = key or os.environ.get(AMAP_KEY_ENV, "").strip()
    if not key:
        raise MissingKeyError()
    return key


async def _fetch_one(
    client: httpx.AsyncClient, semaphore: asyncio.Semaphore, address: str
) -> Weather:
    """查询单个地址（受信号量限流），失败抛 WeatherError 系列异常。"""
    async with semaphore:
        geo = await client.get(AMAP_GEO_URL, params={"address": address})
        geo.raise_for_status()
        body = geo.json()
        # 高德对解析不了的地址返回 ENGINE_RESPONSE_DATA_ERROR，与 key 无效等
        # 真实服务错误不同，统一视为未匹配到地址
        if body.get("status") != "1" and body.get("info") != "ENGINE_RESPONSE_DATA_ERROR":
            raise WeatherError(f"地理编码失败：{body.get('info', '未知错误')}")
        geocodes = body.get("geocodes") or []
        if not geocodes:
            raise CityNotFoundError(address)
        loc = geocodes[0]
        adcode = loc.get("adcode")
        if not adcode:
            raise CityNotFoundError(address)

        resp = await client.get(
            AMAP_WEATHER_URL, params={"city": adcode, "extensions": "base"}
        )
        resp.raise_for_status()
        wbody = resp.json()
        if wbody.get("status") != "1":
            raise WeatherError(f"天气查询失败：{wbody.get('info', '未知错误')}")
        lives = wbody.get("lives") or []
        if not lives:
            raise WeatherError("天气接口没有返回实况数据")
        live = lives[0]

    return Weather(
        location=loc.get("district") or loc.get("city") or loc.get("province") or address,
        description=live.get("weather", "未知"),
        temperature=live.get("temperature", "-"),
        humidity=live.get("humidity", "-"),
        wind_direction=live.get("winddirection", "-"),
        wind_power=live.get("windpower", "-"),
        report_time=live.get("reporttime", "-"),
    )


async def get_weathers(
    addresses: list[str], timeout: float = 15.0, key: str | None = None
) -> list[tuple[str, "Weather | WeatherError"]]:
    """并发查询多个地址，按入参顺序返回 (address, 结果或错误) 列表。

    单个地址失败（找不到、网络错误等）不影响其他地址，
    失败项以 WeatherError 实例表示。
    """
    key = resolve_key(key)
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

    async def task(addr: str) -> tuple[str, "Weather | WeatherError"]:
        # 被高德限流时退避重试；其余失败直接记为该地址的错误
        for attempt in range(QPS_RETRIES + 1):
            try:
                return addr, await _fetch_one(client, semaphore, addr)
            except WeatherError as e:
                if _is_qps_limited(e) and attempt < QPS_RETRIES:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                return addr, e
            except httpx.HTTPError as e:
                return addr, WeatherError(f"网络请求失败：{e}")
        raise AssertionError("unreachable")  # pragma: no cover

    async with httpx.AsyncClient(timeout=timeout, params={"key": key}) as client:
        return await asyncio.gather(*(task(a) for a in addresses))


def get_weather(address: str, timeout: float = 15.0, key: str | None = None) -> Weather:
    """同步查询单个地址，供脚本/服务复用；失败抛 WeatherError 系列异常。"""
    result = asyncio.run(get_weathers([address], timeout=timeout, key=key))[0][1]
    if isinstance(result, WeatherError):
        raise result
    return result
