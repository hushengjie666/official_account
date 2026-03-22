#!/usr/bin/env python3
import argparse
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait


ROOT = Path(__file__).resolve().parent.parent
PREVIEW_DIR = ROOT / ".state" / "previews"
DEFAULT_AUTHOR = "周明川"


def build_driver(driver_exe: Path, debugger_address: str):
    options = ChromeOptions()
    options.add_experimental_option("debuggerAddress", debugger_address)
    driver = webdriver.Chrome(executable_path=str(driver_exe), options=options)
    try:
        driver.set_window_size(1440, 1100)
    except WebDriverException:
        pass
    return driver


def normalize_title(raw: str) -> str:
    return raw.strip().strip("《》\"")


def read_article(md_path: Path):
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = next((normalize_title(line) for line in lines if line.strip()), "")
    if not title:
        raise RuntimeError(f"无法解析标题: {md_path.name}")

    labels = {
        "封面引流一句话": "tagline",
        "留言钩子": "comment_hook",
        "转发钩子": "share_hook",
        "搜索关键词": "keywords",
        "适合转发对象": "share_target",
    }
    values = {v: "" for v in labels.values()}

    body_lines = []
    started = False
    for line in lines[1:]:
        stripped = line.strip()
        if not started and not stripped:
            continue
        if any(stripped.startswith(label) for label in labels):
            break
        started = True
        body_lines.append(line.rstrip())

    def read_field(label: str):
        for idx, line in enumerate(lines):
            stripped = line.strip()
            if not stripped.startswith(label):
                continue
            suffix = stripped[len(label) :].lstrip("：:")
            if suffix:
                return suffix.strip()
            for next_line in lines[idx + 1 :]:
                if next_line.strip():
                    return next_line.strip()
            return ""
        return ""

    for label, key in labels.items():
        values[key] = read_field(label)

    tagline = values["tagline"] or "先看结论，再做决定。"
    digest = tagline if not values["keywords"] else f"{tagline} 关键词：{values['keywords']}"
    return {
        "title": title,
        "tagline": tagline,
        "digest": digest[:120],
        "html": markdownish_to_html(
            "\n".join(body_lines).strip(),
            tagline,
            values["comment_hook"],
            values["share_hook"],
            values["share_target"],
        ),
    }


def inline_markup(text: str) -> str:
    escaped = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def markdownish_to_html(text: str, tagline: str, comment_hook: str, share_hook: str, share_target: str) -> str:
    blocks = [
        '<section style="margin:0 0 24px;padding:18px 20px;border-radius:16px;'
        'background:linear-gradient(135deg,#fff7ef 0%,#fff 100%);border:1px solid #f2dfc9;">'
        '<p style="margin:0;font-size:15px;line-height:1.9;color:#8a4b17;letter-spacing:.5px;">先看结论</p>'
        f'<p style="margin:10px 0 0;font-size:18px;line-height:1.9;color:#222;font-weight:700;">{inline_markup(tagline)}</p>'
        "</section>"
    ]

    for raw in re.split(r"\n\s*\n", text):
        block = raw.strip()
        if not block:
            continue
        if re.match(r"^\d{2}\s+", block):
            first, *rest = block.splitlines()
            blocks.append(
                '<h2 style="margin:34px 0 14px;font-size:21px;line-height:1.6;color:#1f2329;'
                f'font-weight:800;border-left:4px solid #e28b34;padding-left:12px;">{inline_markup(first)}</h2>'
            )
            if rest:
                content = "<br>".join(inline_markup(line) for line in rest)
                blocks.append(
                    '<p style="margin:0 0 18px;font-size:17px;line-height:2;color:#2d3640;text-align:justify;">'
                    f"{content}</p>"
                )
            continue
        if block == "写在最后":
            blocks.append(
                '<h2 style="margin:36px 0 14px;font-size:21px;line-height:1.6;color:#1f2329;'
                'font-weight:800;border-left:4px solid #e28b34;padding-left:12px;">写在最后</h2>'
            )
            continue
        blocks.append(
            '<p style="margin:0 0 18px;font-size:17px;line-height:2;color:#2d3640;text-align:justify;">'
            + "<br>".join(inline_markup(line) for line in block.splitlines())
            + "</p>"
        )

    if comment_hook or share_hook or share_target:
        footer = ['<section style="margin:36px 0 0;padding:18px;border-radius:16px;background:#f8f8f8;border:1px solid #ececec;">']
        if comment_hook:
            footer.append(
                f'<p style="margin:0 0 12px;font-size:16px;line-height:1.9;color:#1f2329;"><strong style="color:#b85c00;">留言区问题：</strong>{inline_markup(comment_hook)}</p>'
            )
        if share_hook:
            footer.append(
                f'<p style="margin:0 0 12px;font-size:16px;line-height:1.9;color:#1f2329;"><strong style="color:#b85c00;">转发建议：</strong>{inline_markup(share_hook)}</p>'
            )
        if share_target:
            footer.append(
                f'<p style="margin:0;font-size:15px;line-height:1.8;color:#5b6570;">适合转发对象：{inline_markup(share_target)}</p>'
            )
        footer.append("</section>")
        blocks.extend(footer)

    return (
        '<section style="max-width:720px;margin:0 auto;padding:6px 0 28px;'
        "font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;\">"
        + "\n".join(blocks)
        + "</section>"
    )


def week_schedule_for_article(article_path: Path):
    match = re.match(r"^(\d{4})(\d{2})(\d{2})", article_path.name)
    if not match:
        return None
    schedule_path = article_path.parent.parent / "02-schedule.md"
    if not schedule_path.exists():
        return None
    article_date = f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    for line in schedule_path.read_text(encoding="utf-8").splitlines():
        if f"| {article_date} |" not in line:
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) >= 4:
            month = str(int(match.group(2)))
            day = str(int(match.group(3)))
            return {"date": parts[0], "ui_date": f"{month}月{day}日", "time": parts[3]}
    return None


def js(driver, script: str, *args):
    return driver.execute_script(script, *args)


def visible_text(driver):
    return js(driver, "return (document.body && document.body.innerText ? document.body.innerText : '');")


def current_token(driver) -> str:
    for handle in driver.window_handles:
        driver.switch_to.window(handle)
        text = driver.current_url + "\n" + (driver.page_source or "")
        match = re.search(r"token=(\d+)", text)
        if match:
            return match.group(1)
    raise RuntimeError("当前会话里没有可用 token")


def click_by_patterns(driver, patterns, timeout=20):
    end = time.time() + timeout
    script = """
const patterns = arguments[0];
const textOf = (el) => (el.innerText || el.textContent || '').trim().replace(/\\s+/g, ' ');
const nodes = Array.from(document.querySelectorAll('button, a, span, div, label, li'));
const matches = [];
for (const el of nodes) {
  if (el.offsetParent === null) continue;
  const text = textOf(el);
  if (!text) continue;
  if (!patterns.some(p => new RegExp(p).test(text))) continue;
  const box = el.getBoundingClientRect();
  const area = Math.max(1, box.width * box.height);
  matches.push({el, text, area, depth: (function(n){let d=0; while(n && n.parentElement){d++; n=n.parentElement;} return d;})(el)});
}
matches.sort((a, b) => a.area - b.area || b.depth - a.depth);
for (const item of matches) {
  item.el.click();
  return item.text;
}
return '';
"""
    while time.time() < end:
        clicked = js(driver, script, patterns)
        if clicked:
            return clicked
        time.sleep(1)
    raise TimeoutException(f"未找到按钮: {patterns}")


def ensure_launcher_page(driver):
    token = current_token(driver)
    target = f"https://mp.weixin.qq.com/cgi-bin/appmsg?begin=0&count=10&type=77&action=list_card&token={token}&lang=zh_CN"
    for handle in driver.window_handles:
        driver.switch_to.window(handle)
        if "action=list_card" in driver.current_url:
            break
    if "action=list_card" not in driver.current_url:
        driver.get(target)
    WebDriverWait(driver, 20).until(
        lambda d: "草稿箱" in visible_text(d) and "新的创作" in visible_text(d)
    )


def devtools_open_new_tab(debugger_address: str, url: str):
    endpoint = f"http://{debugger_address}/json/new?" + urllib.parse.quote(url, safe="")
    req = urllib.request.Request(endpoint, method="PUT")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def open_new_editor_tab(driver, debugger_address: str):
    ensure_launcher_page(driver)
    token = current_token(driver)
    # Legal path: resolve the platform's own new-article URL from the launcher page DOM.
    href = js(
        driver,
        """
const article = Array.from(document.querySelectorAll('a')).find(a => {
  const href = a.getAttribute('href') || '';
  return href.includes('/cgi-bin/appmsg?t=media/appmsg_edit_v2')
    && href.includes('action=edit')
    && href.includes('isNew=1')
    && href.includes('type=77');
});
return article ? (article.getAttribute('href') || '') : '';
""",
    )
    if not href:
        raise RuntimeError("草稿箱入口页没有找到“写新文章/文章”入口")
    if href.startswith("/"):
        href = "https://mp.weixin.qq.com" + href
    if "token=" not in href:
        sep = "&" if "?" in href else "?"
        href = f"{href}{sep}token={token}&lang=zh_CN"

    existing = set(driver.window_handles)
    devtools_open_new_tab(debugger_address, href)
    WebDriverWait(driver, 20).until(lambda d: len(d.window_handles) > len(existing))
    new_handle = next(h for h in driver.window_handles if h not in existing)
    driver.switch_to.window(new_handle)
    WebDriverWait(driver, 30).until(
        lambda d: "appmsg_edit_v2" in d.current_url and "请重新登录" not in visible_text(d) and "登录超时" not in visible_text(d)
    )
    time.sleep(2)


def set_title(driver, title: str):
    script = """
const value = arguments[0];
const nodes = Array.from(document.querySelectorAll('input, textarea, [contenteditable="true"]'));
for (const el of nodes) {
  if (el.offsetParent === null) continue;
  const box = el.getBoundingClientRect();
  const marker = [el.placeholder || '', el.getAttribute('aria-label') || '', el.className || '', el.innerText || ''].join(' ');
  const isTopTitle = box.top < 260 && box.height >= 20 && box.height < 120;
  if (!(/标题|title/i.test(marker) || isTopTitle)) continue;
  el.focus();
  if (el.hasAttribute('contenteditable')) {
    el.innerHTML = '';
    el.textContent = value;
  } else {
    el.value = value;
  }
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return true;
}
return false;
"""
    for _ in range(20):
        if js(driver, script, title):
            return
        time.sleep(1)
    raise RuntimeError("未找到标题输入框")


def set_editor_html(driver, article_html: str):
    script = """
const html = arguments[0];
const nodes = Array.from(document.querySelectorAll('[contenteditable="true"], div[role="textbox"]'));
for (const el of nodes) {
  if (el.offsetParent === null) continue;
  const box = el.getBoundingClientRect();
  if (box.height < 180) continue;
  el.focus();
  el.innerHTML = html;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return true;
}
return false;
"""
    for _ in range(20):
        if js(driver, script, article_html):
            return
        time.sleep(1)
    raise RuntimeError("未找到正文编辑器")


def set_digest(driver, digest: str):
    script = """
const value = arguments[0];
for (const el of Array.from(document.querySelectorAll('input, textarea'))) {
  if (el.offsetParent === null) continue;
  const marker = [el.placeholder || '', el.name || '', el.className || ''].join(' ');
  if (!/摘要|digest|描述|简介/i.test(marker)) continue;
  el.focus();
  el.value = value;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return true;
}
return false;
"""
    js(driver, script, digest)


def upload_first_file_input(driver, file_path: Path):
    for item in driver.find_elements_by_css_selector("input[type='file']"):
        try:
            item.send_keys(str(file_path.resolve()))
            time.sleep(3)
            return True
        except Exception:
            continue
    return False


def set_cover(driver, cover_path: Path):
    if not cover_path.exists():
        raise RuntimeError(f"封面不存在: {cover_path}")
    if not upload_first_file_input(driver, cover_path):
        raise RuntimeError("未找到可用图片上传入口")
    # Validate result instead of assuming success.
    tail = visible_text(driver)
    if "拖拽或选择封面" in tail:
        raise RuntimeError("封面上传后页面仍显示“拖拽或选择封面”")


def set_original(driver, author: str):
    click_by_patterns(driver, [r"原创", r"声明原创"], timeout=15)
    script = """
const value = arguments[0];
for (const el of Array.from(document.querySelectorAll('input, textarea'))) {
  if (el.offsetParent === null) continue;
  const marker = [el.placeholder || '', el.name || '', el.className || ''].join(' ');
  if (!/作者|author/i.test(marker)) continue;
  el.focus();
  el.value = value;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return true;
}
return false;
"""
    js(driver, script, author)
    try:
        click_by_patterns(driver, [r"确认", r"确定", r"完成"], timeout=8)
    except TimeoutException:
        pass


def send_preview(driver, wxid: str):
    click_by_patterns(driver, [r"预览"], timeout=10)
    script = """
const value = arguments[0];
for (const el of Array.from(document.querySelectorAll('input, textarea'))) {
  if (el.offsetParent === null) continue;
  const marker = [el.placeholder || '', el.name || '', el.className || ''].join(' ');
  if (!/微信号|微信ID|接收者|预览/i.test(marker)) continue;
  el.focus();
  el.value = value;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return true;
}
return false;
"""
    for _ in range(5):
        if js(driver, script, wxid):
            click_by_patterns(driver, [r"发送预览", r"发送", r"确认"], timeout=10)
            time.sleep(2)
            return True
        time.sleep(1)
    return False


def save_draft(driver):
    click_by_patterns(driver, [r"保存为草稿", r"保存"], timeout=15)
    time.sleep(2)


def set_schedule(driver, ui_date: str, publish_time: str):
    click_by_patterns(driver, [r"发表", r"发布"], timeout=10)
    click_by_patterns(driver, [r"定时发表"], timeout=15)
    click_by_patterns(driver, [re.escape(ui_date)], timeout=10)
    script = """
const value = arguments[0];
for (const el of Array.from(document.querySelectorAll('input'))) {
  if (el.offsetParent === null) continue;
  const marker = [el.placeholder || '', el.value || '', el.className || ''].join(' ');
  if (!/(\\d{2}:\\d{2}|time)/i.test(marker)) continue;
  el.focus();
  el.value = value;
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return true;
}
return false;
"""
    if not js(driver, script, publish_time):
        raise RuntimeError("未找到定时输入框")
    click_by_patterns(driver, [r"发表", r"发布"], timeout=10)
    try:
        click_by_patterns(driver, [r"继续发表"], timeout=8)
    except TimeoutException:
        pass


def wait_for_stop_point(driver, timeout=25):
    end = time.time() + timeout
    while time.time() < end:
        text = visible_text(driver)
        if "微信验证" in text or "扫码后" in text or "管理员" in text:
            return "verification"
        if "定时发表" in text and ("03月" in text or "20:20" in text):
            return "submitted"
        time.sleep(1)
    return "submitted"


def publish_article(driver, debugger_address: str, md_path: Path, preview_wxid: str, author: str, action: str):
    article = read_article(md_path)
    schedule = week_schedule_for_article(md_path)
    cover_path = md_path.parent.parent / "images" / f"{md_path.name[:8]}.png"
    open_new_editor_tab(driver, debugger_address)
    print("Working on:", article["title"])
    set_title(driver, article["title"])
    print("title ok")
    set_editor_html(driver, article["html"])
    print("body ok")
    set_digest(driver, article["digest"])
    print("digest ok")
    set_cover(driver, cover_path)
    print("cover ok")
    set_original(driver, author)
    print("original ok")
    if preview_wxid:
        print("preview=", send_preview(driver, preview_wxid))
    save_draft(driver)
    print("draft ok")
    if action == "publish":
        if not schedule:
            raise RuntimeError("未找到排期")
        set_schedule(driver, schedule["ui_date"], schedule["time"])
        return wait_for_stop_point(driver)
    return "draft"


def collect_articles(path: Path):
    if path.is_dir():
        return sorted(p for p in path.glob("*.md") if re.match(r"^\d{8} ", p.name))
    return [path]


def main():
    parser = argparse.ArgumentParser(description="Single-window WeChat OA publisher")
    parser.add_argument("article", help="Markdown file or articles directory")
    parser.add_argument("--driver", required=True)
    parser.add_argument("--debugger-address", required=True)
    parser.add_argument("--preview-wxid", default="")
    parser.add_argument("--author", default=DEFAULT_AUTHOR)
    parser.add_argument("--action", choices=["draft", "publish"], default="publish")
    parser.add_argument("--from-date", default="")
    parser.add_argument("--to-date", default="")
    args = parser.parse_args()

    article_path = Path(args.article).resolve()
    driver_exe = Path(args.driver).resolve()
    articles = collect_articles(article_path)
    if args.from_date:
        articles = [p for p in articles if p.name[:8] >= args.from_date]
    if args.to_date:
        articles = [p for p in articles if p.name[:8] <= args.to_date]
    if not articles:
        raise SystemExit("没有匹配的文章")

    driver = build_driver(driver_exe, args.debugger_address)
    for idx, md_path in enumerate(articles, start=1):
        print(f"[{idx}/{len(articles)}] Processing {md_path.name}")
        result = publish_article(driver, args.debugger_address, md_path, args.preview_wxid, args.author, args.action)
        print("Result:", result)
        if result == "verification":
            print("Reached verification stop point.")
            break
        time.sleep(2)


if __name__ == "__main__":
    main()
