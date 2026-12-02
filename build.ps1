# build.ps1 — typer-demo 一键打包脚本（onefile）
# 用法: .\build.ps1
# 产物: dist\typer-demo.exe（约 16MB，含 SSL）

$ErrorActionPreference = "Continue"  # PS5.1: uv/pyinstaller 的 stderr 进度输出不能被包装成终止错误
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

# ---- 1. 前置检查 ----
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "[错误] uv 不在 PATH 中" -ForegroundColor Red
    exit 1
}
$UpxDir = "tools/upx/upx-5.0.2-win64"
$UpxArgs = @()
if (Test-Path (Join-Path $Root "$UpxDir/upx.exe")) {
    $UpxArgs = @("--upx-dir", $UpxDir)
} else {
    Write-Warning "未找到 UPX（$UpxDir），跳过压缩，体积会多 ~1.5MB"
}

# ---- 2. 同步依赖（含 pyinstaller 开发依赖） ----
uv sync
if ($LASTEXITCODE -ne 0) { exit 1 }

# ---- 3. PyInstaller 打包 ----
# 注意：不要加 --optimize 2（会剥 docstring，导致 --help 里命令说明消失）
$Excludes = @(
    "unittest", "doctest", "pydoc", "pydoc_data",
    "curses", "multiprocessing", "_multiprocessing"
)
$PyiArgs = @(
    "run", "pyinstaller",
    "--onefile", "--name", "typer-demo",
    "--clean", "--noconfirm"
) + $UpxArgs
foreach ($m in $Excludes) { $PyiArgs += @("--exclude-module", $m) }
$PyiArgs += "src/typer_demo/__init__.py"

uv @PyiArgs
if ($LASTEXITCODE -ne 0) {
    Write-Host "[错误] PyInstaller 构建失败" -ForegroundColor Red
    exit 1
}

# ---- 4. 冒烟测试 ----
# a) exe 能运行
$help = & ".\dist\typer-demo.exe" --help
if ($LASTEXITCODE -ne 0) {
    Write-Host "[错误] exe 运行失败（exit $LASTEXITCODE）" -ForegroundColor Red
    exit 1
}
# b) 命令说明存在（防 docstring 被剥的回归检查）
if (($help -join "`n") -notmatch "实况天气") {
    Write-Host "[错误] 回归：--help 里命令说明缺失（docstring 被剥？检查是否误加 --optimize 2）" -ForegroundColor Red
    exit 1
}

# ---- 5. 清理中间产物（仅成功后；失败时保留 build\ 便于排查） ----
if (Test-Path ".\build") { Remove-Item -Recurse -Force ".\build" }
if (Test-Path ".\typer-demo.spec") { Remove-Item -Force ".\typer-demo.spec" }

# ---- 6. 完成 ----
$SizeMb = (Get-Item ".\dist\typer-demo.exe").Length / 1MB
Write-Host ("构建成功: dist\typer-demo.exe  {0:N1} MB" -f $SizeMb) -ForegroundColor Green
