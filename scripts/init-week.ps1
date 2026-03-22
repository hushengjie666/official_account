param(
    [Parameter(Mandatory = $true)]
    [string]$WeekId
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$weekDir = Join-Path $root ("weeks\" + $WeekId)
$articlesDir = Join-Path $weekDir "articles"
$imagesDir = Join-Path $weekDir "images"

New-Item -ItemType Directory -Force -Path $weekDir, $articlesDir, $imagesDir | Out-Null

function Write-IfMissing {
    param(
        [string]$Path,
        [string]$Content
    )

    if (-not (Test-Path $Path)) {
        Set-Content -LiteralPath $Path -Value $Content -Encoding UTF8
        Write-Host "[CREATED] $Path"
    } else {
        Write-Host "[SKIP]    $Path"
    }
}

$readme = @"
# $WeekId 周执行包

## 执行顺序
1. 先看 `../../ops/reports/account-diagnosis.md`
2. 再看 `../../ops/reports/launch-plan.md`
3. 再补 `01-review.md`
4. 再补 `02-schedule.md`
5. 再补 `03-topic-pool.md`
6. 再补 `04-image-plan.md`
7. 最后在 `articles/` 里完成 7 篇文章
"@

$review = @"
# 本周复盘（$WeekId）

## 数据来源
- 趋势文件：
- 复盘区间：

## 数据结论
- 阅读中位数：
- 最近 7 天均值：
- 前 7 天均值：
- 分享人数：
- 收藏人数：

## 渠道结构
- 推荐流量占比：
- 搜一搜流量占比：
- 私域流量占比：
- 主页与其他占比：

## 高表现内容共性
1.
2.
3.

## 低表现内容问题
1.
2.
3.

## 下周动作
1.
2.
3.
"@

$schedule = @"
# 本周排期（$WeekId）

| 日期 | 支柱 | 标题方向 | 发布时间 |
|---|---|---|---|
| D1 | 钱 | 待定 | 20:20 |
| D2 | 状态 | 待定 | 20:20 |
| D3 | 关系 | 待定 | 20:20 |
| D4 | 决策 | 待定 | 20:20 |
| D5 | 钱 | 待定 | 20:20 |
| D6 | 关系 | 待定 | 20:20 |
| D7 | 状态 | 待定 | 20:20 |
"@

$topics = @"
# 选题池（$WeekId）

至少 14 个候选题，每个题提供 A/B 标题。
"@

$imagePlan = @"
# 图片计划（$WeekId）

## 通用要求
1. 1280x720
2. 不出现日期
3. 主标题 1 秒可读
4. 引流短句要有收益或代价

## 每日方案
- D1：
- D2：
- D3：
- D4：
- D5：
- D6：
- D7：
"@

$imageReadme = @"
# 图片目录说明（$WeekId）

1. 图片文件名使用 `YYYYMMDD.png`
2. 与 `articles/` 中文章日期一一对应
3. 图片里不出现日期文字
"@

Write-IfMissing -Path (Join-Path $weekDir "README.md") -Content $readme
Write-IfMissing -Path (Join-Path $weekDir "01-review.md") -Content $review
Write-IfMissing -Path (Join-Path $weekDir "02-schedule.md") -Content $schedule
Write-IfMissing -Path (Join-Path $weekDir "03-topic-pool.md") -Content $topics
Write-IfMissing -Path (Join-Path $weekDir "04-image-plan.md") -Content $imagePlan
Write-IfMissing -Path (Join-Path $imagesDir "README.md") -Content $imageReadme

Write-Host ""
Write-Host "完成：$WeekId 周目录初始化完成。"

