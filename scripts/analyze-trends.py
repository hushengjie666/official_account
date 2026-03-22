import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

try:
    import win32com.client as win32
except ImportError as exc:
    raise SystemExit("win32com is required to export .xls files") from exc


ROOT = Path(__file__).resolve().parent.parent
TREND_DIR = ROOT / "数据趋势"
REPORT_PATH = ROOT / "ops" / "reports" / "latest-trend-report.md"


def export_latest_xls_to_csv() -> Path:
    xls_files = sorted(TREND_DIR.glob("*.xls"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not xls_files:
        raise SystemExit("No .xls file found in 数据趋势/")

    latest = xls_files[0]
    csv_path = TREND_DIR / "_latest_export.csv"

    excel = win32.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(latest))
        wb.Worksheets(1).SaveAs(str(csv_path), 6)
        wb.Close(False)
    finally:
        excel.Quit()

    return csv_path


def parse_csv(csv_path: Path):
    rows = []
    with csv_path.open("r", encoding="gbk", newline="") as fh:
        rows = list(csv.reader(fh))

    maxlen = max(len(row) for row in rows)
    rows = [row + [""] * (maxlen - len(row)) for row in rows]

    channel = []
    share = []
    articles = []

    for row in rows:
        if row[0].startswith("2026-") and row[1] and row[2]:
            try:
                channel.append((row[0], row[1], int(float(row[2]))))
            except ValueError:
                pass

        if row[4].startswith("2026-") and row[5] != "":
            try:
                share.append(
                    (row[4], int(float(row[5])), int(float(row[7] or 0)), int(float(row[8] or 0)))
                )
            except ValueError:
                pass

        if row[11].isdigit() and row[12] and row[13] != "":
            try:
                articles.append((row[10], row[11], row[12], int(float(row[13]))))
            except ValueError:
                pass

    return channel, share, articles


def build_report(channel, share, articles) -> str:
    all_daily = [v for _, ch, v in channel if ch == "全部"]
    median = statistics.median(all_daily)
    avg = round(statistics.mean(all_daily), 2)

    by_date = {d: v for d, ch, v in channel if ch == "全部"}
    dates = sorted(by_date)
    last7 = dates[-7:]
    prev7 = dates[-14:-7]
    last7_avg = round(sum(by_date[d] for d in last7) / len(last7), 2)
    prev7_avg = round(sum(by_date[d] for d in prev7) / len(prev7), 2)

    by_date_ch = defaultdict(dict)
    for d, ch, v in channel:
        by_date_ch[d][ch] = v

    mix_lines = []
    for d in last7:
        total = by_date_ch[d].get("全部", 0)
        if not total:
            continue
        recommend = by_date_ch[d].get("推荐", 0)
        search = by_date_ch[d].get("搜一搜", 0)
        private = (
            by_date_ch[d].get("公众号消息", 0)
            + by_date_ch[d].get("聊天会话", 0)
            + by_date_ch[d].get("朋友圈", 0)
        )
        home_other = by_date_ch[d].get("公众号主页", 0) + by_date_ch[d].get("其他", 0)
        mix_lines.append(
            f"- {d}：总阅读 {total}，推荐 {recommend / total:.1%}，搜一搜 {search / total:.1%}，私域 {private / total:.1%}，主页+其他 {home_other / total:.1%}"
        )

    all_articles = [row for row in articles if row[0] == "全部"]
    top_articles = sorted(all_articles, key=lambda row: row[3], reverse=True)[:10]
    article_lines = [f"- {pd}《{title}》：{readers}" for _, pd, title, readers in top_articles]

    total_share = sum(s for _, s, _, _ in share)
    total_collect = sum(c for _, _, c, _ in share)

    return "\n".join(
        [
            "# 最新趋势报告",
            "",
            "## 核心数字",
            f"- 日阅读中位数：{median}",
            f"- 日阅读均值：{avg}",
            f"- 最近 7 天均值：{last7_avg}",
            f"- 前 7 天均值：{prev7_avg}",
            f"- 分享人数总计：{total_share}",
            f"- 收藏人数总计：{total_collect}",
            "",
            "## 最近 7 天渠道结构",
            *mix_lines,
            "",
            "## 历史头部内容",
            *article_lines,
        ]
    )


def main():
    csv_path = export_latest_xls_to_csv()
    channel, share, articles = parse_csv(csv_path)
    report = build_report(channel, share, articles)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(str(REPORT_PATH))


if __name__ == "__main__":
    main()
