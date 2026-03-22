#!/usr/bin/env python3
import os
import re
import sys
import textwrap
import random
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter


W, H = 1280, 720


def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def parse_md(md_path: Path):
    text = md_path.read_text(encoding="utf-8")
    lines = [ln.strip() for ln in text.splitlines()]
    title = ""
    tagline = ""

    for ln in lines:
        if ln:
            title = ln.strip("《》")
            break

    for i, ln in enumerate(lines):
        if ln.startswith("封面引流一句话"):
            right = ln.split("：", 1)
            if len(right) == 2 and right[1].strip():
                tagline = right[1].strip()
            else:
                j = i + 1
                while j < len(lines) and not lines[j]:
                    j += 1
                if j < len(lines):
                    tagline = lines[j].strip()
            break

    if not tagline:
        tagline = "看懂问题，才能真正改变结果"
    return title, tagline


def pick_theme(title: str):
    t = title
    if "情绪" in t or "焦虑" in t or "内耗" in t:
        return ((19, 34, 60), (60, 95, 146), (255, 188, 104), (88, 197, 255), "情绪自救")
    if "关系" in t or "边界" in t:
        return ((28, 44, 57), (72, 102, 130), (255, 174, 138), (115, 232, 204), "关系清醒")
    if "没钱" in t or "收入" in t:
        return ((33, 49, 40), (77, 109, 83), (255, 197, 118), (180, 228, 120), "现实策略")
    if "周末" in t or "时间" in t:
        return ((31, 56, 92), (81, 123, 178), (255, 202, 138), (145, 220, 255), "状态重置")
    if "比较" in t or "同龄人" in t:
        return ((50, 40, 78), (102, 82, 142), (255, 176, 126), (196, 184, 255), "心理成长")
    return ((24, 40, 72), (62, 95, 138), (246, 183, 108), (112, 212, 255), "深度拆解")


def draw_gradient(img: Image.Image, c1, c2):
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / float(H - 1)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))


def add_glow(img: Image.Image, cx, cy, radius, color):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.45))
    img.alpha_composite(layer)


def add_texture(img: Image.Image, seed: int):
    random.seed(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # dotted grain
    for _ in range(1400):
        x = random.randint(0, W - 1)
        y = random.randint(0, H - 1)
        a = random.randint(8, 22)
        d.point((x, y), fill=(255, 255, 255, a))

    # subtle waves
    for i in range(4):
        y0 = 120 + i * 140
        pts = []
        for x in range(0, W + 1, 16):
            y = y0 + int(10 * random.random()) + int(18 * (random.random() - 0.5))
            pts.append((x, y))
        d.line(pts, fill=(255, 255, 255, 22), width=2)

    img.alpha_composite(layer)


def add_bottom_gradient_line(draw: ImageDraw.ImageDraw, accent):
    for x in range(W):
        t = x / float(W - 1)
        r = int(accent[0] * (1 - t) + 255 * t)
        g = int(accent[1] * (1 - t) + 210 * t)
        b = int(accent[2] * (1 - t) + 160 * t)
        draw.line([(x, H - 6), (x, H)], fill=(r, g, b))


def split_headline(title: str):
    parts = re.split(r"[，,:：。？！]", title)
    parts = [p.strip() for p in parts if p.strip()]
    if len(parts) >= 2:
        main = parts[0]
        sub = parts[1]
    else:
        main = title
        sub = ""
    return main, sub


def simplify_for_ent(title: str):
    main, sub = split_headline(title)
    main = main.replace("的人", "").strip()
    if len(main) > 12:
        main = main[:12]

    m = re.search(r"(\d+)\s*个[^，。？！]*", title)
    if m:
        hook = f"多数人都踩这{m.group(1)}个坑"
        badge = f"{m.group(1)}个陷阱"
    else:
        hook = sub if sub else "多数人都忽略了关键点"
        if len(hook) > 14:
            hook = hook[:14]
        badge = "重点必看"
    return main, hook, badge


def fit_multiline(draw, text, max_width, max_lines, start_size, min_size=36):
    size = start_size
    while size >= min_size:
        font = load_font(size)
        lines = textwrap.wrap(text, width=max(8, int(max_width / (size * 0.95))))
        if len(lines) <= max_lines:
            ok = True
            for ln in lines:
                if draw.textbbox((0, 0), ln, font=font)[2] > max_width:
                    ok = False
                    break
            if ok:
                return font, lines
        size -= 2
    font = load_font(min_size)
    lines = textwrap.wrap(text, width=max(8, int(max_width / (min_size * 0.95))))[:max_lines]
    return font, lines


def frosted_panel(img: Image.Image, box, radius=32):
    x1, y1, x2, y2 = box
    crop = img.crop(box).filter(ImageFilter.GaussianBlur(12))
    img.paste(crop, box)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=(8, 13, 22, 132), outline=(255, 255, 255, 92), width=2)
    img.alpha_composite(layer)


def render_cover(title: str, tagline: str, out_path: Path):
    bg1, bg2, accent, accent2, badge = pick_theme(title)
    seed = sum(ord(c) for c in out_path.stem)

    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_gradient(img, bg1, bg2)
    add_glow(img, 160, 110, 250, (255, 255, 255, 50))
    add_glow(img, 1040, 210, 280, (accent2[0], accent2[1], accent2[2], 110))
    add_glow(img, 980, 560, 280, (accent[0], accent[1], accent[2], 76))
    add_texture(img, seed)

    # left text area panel
    panel_box = (80, 92, 860, 628)
    frosted_panel(img, panel_box, radius=30)

    # right focal block (abstract portrait/subject area)
    frosted_panel(img, (900, 116, 1224, 610), radius=30)

    draw = ImageDraw.Draw(img)
    # minimal top bar
    draw.rectangle((0, 0, W, 74), fill=(7, 11, 18, 215))
    draw.text((52, 20), "公众号精选", font=load_font(30), fill=(242, 246, 252))
    draw.rounded_rectangle((1110, 16, 1228, 56), radius=10, fill=(accent[0], accent[1], accent[2], 250))
    draw.text((1137, 24), "热点", font=load_font(24), fill=(20, 24, 30))

    # right focal illustration
    draw.ellipse((960, 194, 1162, 396), fill=(accent2[0], accent2[1], accent2[2], 115))
    draw.ellipse((1002, 230, 1122, 350), fill=(255, 255, 255, 170))
    draw.rounded_rectangle((940, 430, 1182, 506), radius=14, fill=(5, 8, 15, 190))
    draw.text((975, 449), "点开看全解析", font=load_font(30), fill=(255, 255, 255))

    # topic badge
    badge_font = load_font(30)
    badge_w = draw.textbbox((0, 0), badge, font=badge_font)[2] + 62
    draw.rounded_rectangle((120, 138, 120 + badge_w, 196), radius=16, fill=(0, 0, 0, 175))
    draw.text((150, 152), badge, font=badge_font, fill=(255, 255, 255))

    main, sub = split_headline(title)
    main_font, main_lines = fit_multiline(draw, main, max_width=680, max_lines=2, start_size=76, min_size=52)
    y = 230
    for ln in main_lines:
        draw.text((128 + 3, y + 3), ln, font=main_font, fill=(0, 0, 0, 180))
        draw.text((128, y), ln, font=main_font, fill=(255, 255, 255))
        y += int(main_font.size * 1.15)

    if sub:
        subf, sub_lines2 = fit_multiline(draw, sub, max_width=680, max_lines=1, start_size=56, min_size=42)
        for ln in sub_lines2:
            draw.text((128 + 2, y + 2), ln, font=subf, fill=(0, 0, 0, 165))
            draw.text((128, y), ln, font=subf, fill=(235, 244, 255))
            y += int(subf.size * 1.08)

    sub_lines = textwrap.wrap(tagline, width=18)[:2]
    sub_text = "\n".join(sub_lines)
    sub_font = load_font(40)
    bbox = draw.multiline_textbbox((0, 0), sub_text, font=sub_font, spacing=10)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = 126
    y = max(494, y + 10)

    # CTA chip
    chip = (x - 30, y - 16, x + tw + 30, y + th + 18)
    draw.rounded_rectangle(chip, radius=16, fill=(8, 12, 20, 210), outline=(255, 255, 255, 120), width=2)
    draw.multiline_text((x, y), sub_text, font=sub_font, fill=accent, spacing=12, align="center")

    # bottom action bar
    draw.rectangle((0, 650, W, 714), fill=(9, 13, 22, 230))
    draw.text((52, 668), "3分钟看懂关键点，少走弯路。", font=load_font(30), fill=(242, 245, 250))
    draw.rounded_rectangle((1028, 662, 1222, 706), radius=11, fill=(accent[0], accent[1], accent[2], 255))
    draw.text((1070, 672), "点我看", font=load_font(26), fill=(21, 26, 34))

    add_bottom_gradient_line(draw, accent)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(str(out_path), "PNG", optimize=True)


def render_ent_cover(title: str, tagline: str, out_path: Path):
    # Entertainment "hot-list" style: stronger contrast, bigger hook words.
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_gradient(img, (34, 0, 0), (130, 18, 14))
    add_glow(img, 170, 140, 260, (255, 204, 120, 150))
    add_glow(img, 1020, 180, 320, (255, 88, 52, 130))
    add_texture(img, sum(ord(c) for c in out_path.stem) + 99)
    draw = ImageDraw.Draw(img)

    # Top bar
    draw.rectangle((0, 0, W, 74), fill=(22, 8, 8, 224))
    draw.text((48, 19), "今日高热话题", font=load_font(30), fill=(255, 246, 226))
    draw.rounded_rectangle((1080, 16, 1228, 58), radius=10, fill=(255, 199, 74))
    draw.text((1114, 25), "必看", font=load_font(24), fill=(40, 20, 10))

    # Main panel
    frosted_panel(img, (58, 96, 916, 620), radius=26)
    draw = ImageDraw.Draw(img)

    main, hook, badge = simplify_for_ent(title)
    main_font, main_lines = fit_multiline(draw, main, max_width=780, max_lines=2, start_size=94, min_size=62)
    y = 190
    for ln in main_lines:
        draw.text((94 + 4, y + 4), ln, font=main_font, fill=(0, 0, 0, 190))
        draw.text((94, y), ln, font=main_font, fill=(255, 255, 255))
        y += int(main_font.size * 1.12)

    hook_font, hook_lines = fit_multiline(draw, hook, max_width=760, max_lines=1, start_size=58, min_size=42)
    for ln in hook_lines:
        draw.text((94 + 3, y + 3), ln, font=hook_font, fill=(0, 0, 0, 180))
        draw.text((94, y), ln, font=hook_font, fill=(255, 223, 126))
        y += int(hook_font.size * 1.08)

    # Tagline chip
    short_tag = re.split(r"[，。]", tagline)[0].strip()
    if not short_tag:
        short_tag = tagline
    if len(short_tag) > 16:
        short_tag = short_tag[:16]
    tag_lines = textwrap.wrap(short_tag, width=16)[:2]
    tag_text = "\n".join(tag_lines)
    tag_font = load_font(40)
    bbox = draw.multiline_textbbox((0, 0), tag_text, font=tag_font, spacing=10)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx, ty = 94, max(506, y + 14)
    draw.rounded_rectangle((tx - 24, ty - 14, tx + tw + 24, ty + th + 16), radius=14, fill=(20, 10, 10, 220), outline=(255, 214, 120), width=3)
    draw.multiline_text((tx, ty), tag_text, font=tag_font, fill=(255, 200, 110), spacing=10)

    # Right visual + burst
    frosted_panel(img, (944, 116, 1226, 610), radius=24)
    draw = ImageDraw.Draw(img)
    draw.ellipse((986, 186, 1176, 376), fill=(255, 174, 72, 178))
    draw.ellipse((1032, 232, 1130, 330), fill=(255, 240, 215, 225))
    draw.rounded_rectangle((966, 430, 1200, 506), radius=14, fill=(30, 14, 14, 220))
    draw.text((1006, 449), "点开看细节", font=load_font(30), fill=(255, 247, 225))
    draw.polygon([(956, 146), (1020, 108), (1062, 154), (1028, 212), (964, 196)], fill=(255, 215, 95))
    draw.text((976, 151), badge, font=load_font(24), fill=(45, 24, 8))

    # Bottom CTA
    draw.rectangle((0, 650, W, 714), fill=(20, 10, 10, 230))
    draw.text((50, 668), "先看这条，再决定下一步怎么做。", font=load_font(30), fill=(255, 241, 220))
    draw.rounded_rectangle((1016, 662, 1224, 706), radius=11, fill=(255, 202, 78))
    draw.text((1062, 672), "马上看", font=load_font(26), fill=(42, 22, 10))
    add_bottom_gradient_line(draw, (255, 178, 88))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(str(out_path), "PNG", optimize=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("week_dir", help="Week directory path")
    parser.add_argument("--style", choices=["deep", "ent"], default="deep")
    parser.add_argument("--date", help="Generate only one date, e.g. 20260309")
    args = parser.parse_args()

    week_dir = Path(args.week_dir).resolve()
    if not week_dir.exists():
        print(f"Week dir not found: {week_dir}")
        sys.exit(1)

    # Support both legacy layout:
    #   发文内容/<week>/*.md + 横版引流图片/
    # and new layout:
    #   weeks/<week>/articles/*.md + images/
    if (week_dir / "articles").exists():
        md_root = week_dir / "articles"
        img_dir = week_dir / "images"
    else:
        md_root = week_dir
        img_dir = week_dir / "横版引流图片"

    md_files = sorted(
        f
        for f in md_root.glob("*.md")
        if re.match(r"^\d{8} ", f.name)
    )
    if args.date:
        md_files = [f for f in md_files if f.name.startswith(args.date)]

    if not md_files:
        print("No daily markdown files found.")
        sys.exit(1)

    created = 0
    for md in md_files:
        date = md.name[:8]
        title, tagline = parse_md(md)
        out = img_dir / f"{date}.png"
        if args.style == "ent":
            render_ent_cover(title, tagline, out)
        else:
            render_cover(title, tagline, out)
        created += 1
        print(f"[OK] {out.name}")

    print(f"Done. Generated {created} image(s).")


if __name__ == "__main__":
    main()
