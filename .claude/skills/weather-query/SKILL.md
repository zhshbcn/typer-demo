---
name: weather-query
description: 查询中国区县级实况天气（高德数据）。当用户询问天气、气温、是否下雨、风力，或需要天气信息辅助其他任务时使用。支持一次并发查询多个区县。
---

# 天气实况查询

通过 `typer-demo` 命令行工具调用高德 API 查询区县级实况天气，输出 JSON。
工具的所在目录已配置在用户 `Path` 环境变量中，直接用命令名调用即可，**不要写绝对路径**。

## 前置检查

若 `typer-demo` 命令不存在（不在 PATH 中），**不要猜测或拼造路径**，告知用户：
typer-demo 的 exe 所在目录（默认构建产物为 typer-demo 仓库的 `dist\`）需要加入用户 `Path`
环境变量并重开终端。exe 的来源与一键打包见 https://github.com/zhshbcn/typer-demo 。

## 调用方式

```powershell
typer-demo weather <地址1> <地址2> ... --json
```

Git Bash 下写法相同。

- 支持多个地址并发查询（空格分隔）
- 地址精确到区县效果最好；同名地名（如"朝阳"、"鼓楼"）务必加城市前缀，如 `北京市朝阳区`、`南京市鼓楼区`
- 超时等其他参数见 `--help`；退出码 0=全部成功，1=任一失败

## 结果解析

JSON 结构（UTF-8，无彩色控制符）：

```json
{
  "total": 2,
  "failed": 1,
  "results": [
    {
      "address": "海淀区",
      "ok": true,
      "location": "海淀区",
      "description": "阴",
      "temperature": "9",
      "humidity": "49",
      "wind_direction": "东北",
      "wind_power": "≤3",
      "report_time": "2026-12-02 15:08:59"
    },
    { "address": "不存在XYZ", "ok": false, "error": "找不到地址：不存在XYZ" }
  ]
}
```

- `ok: true` → 展示 `location`（实际定位到的区县）、`description`、`temperature`（°C）、`humidity`（%）、`wind_direction`/`wind_power`、`report_time`（数据发布时间，向用户注明时效）
- `ok: false` → 把 `error` 转述给用户；多城查询时只报失败的，其余照常展示
- 顶层 `error` 字段出现（无 `results`）→ 通常是缺 API key，提示用户执行 `setx AMAP_API_KEY "高德key"` 并重开终端

## 注意

- 高德对解析不了的地址会模糊匹配到真实地名（如"不存在XYZ"→ 正镶白旗），展示时以 `location` 为准，发现与用户意图不符要指出
- 温度、湿度为字符串数值，展示前不要做无谓的类型转换假设
