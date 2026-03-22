# 图片工作流（周更版）

目标：每篇文章配 1 张 `1280x720` 横版引流图，命名与文章日期一致。

## 1. 产出标准

1. 文件名：`YYYYMMDD.png`
2. 尺寸：`1280x720`
3. 图中文字：主标题 + 引流短句
4. 风格来源：当周 `设计思路.md`
5. 图内禁止出现日期文字
6. 画面必须包含：渐变背景、视觉主体区、文字承载区
7. 目标导向：让读者产生“点开了解”的欲望，而不是只做信息展示

## 1.1 高点击设计原则（强制）

1. 首屏 1 秒读懂：主标题最多 2 行，不能拥挤。
2. 冲突优先：主标题体现问题冲突，副句给收益承诺。
3. 焦点唯一：页面必须有一个视觉中心，避免元素平均分布。
4. 文案分层：主标题 > 引流短句 > 行动按钮，层级不可反转。
5. 样式克制：避免过多装饰和无意义图标，优先可读性与冲击力。

## 1.2 V1 默认风格（爆款热榜风）

该风格为当前默认出图风格，目标是“第一眼想点开”。

版式结构：
1. 顶部：`今日高热话题` + `必看`标签
2. 左侧主区：超大主标题（冲突词）+ 一行结果句
3. 右侧焦点区：视觉焦点 + 数字爆点贴（如 `3个陷阱`）
4. 底部：行动条（如 `先看这条...`）+ `马上看`按钮

文案规则：
1. 主标题优先保留冲突核心词，建议 6-12 字。
2. 第二行必须有收益/代价表达（如“多数人都踩这3个坑”）。
3. 引流短句建议压缩为 8-16 字，避免长句。
4. 必须出现数字钩子（如 3、4、5），增强点击动机。

视觉规则：
1. 主配色使用高对比热榜色（红/黑/金）或题材对应高对比配色。
2. 保留大面积留白，避免文字挤满全图。
3. 图片内禁止日期文字。
4. 统一输出 `1280x720` PNG。

## 2. 快速生成方式（Pillow）

依赖：

```bash
pip install pillow
```

脚本模板（保存为 `generate_images.py`）：

```python
from PIL import Image, ImageDraw, ImageFont
import os
import textwrap

def font(size):
    for p in ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_cover(title, tagline, out, bg=(26, 46, 70), accent=(240, 170, 90)):
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)

    # 主标题
    f1 = font(64)
    lines = textwrap.wrap(title, width=14)
    y = 190
    for line in lines:
        tw = d.textbbox((0, 0), line, font=f1)[2]
        x = (w - tw) // 2
        d.text((x, y), line, font=f1, fill=(255, 255, 255))
        y += 80

    # 引流短句
    f2 = font(38)
    tw = d.textbbox((0, 0), tagline, font=f2)[2]
    x = (w - tw) // 2
    d.rounded_rectangle((x - 28, y + 10, x + tw + 28, y + 76), radius=14, fill=(0, 0, 0))
    d.text((x, y + 20), tagline, font=f2, fill=accent)

    img.save(out, "PNG", optimize=True)

if __name__ == "__main__":
    # 按当天文章改 title/tagline/out
    make_cover(
        title="越努力越内耗的人，通常卡在这3个假勤奋动作里",
        tagline="止损不是放弃，是把力气用在对的地方",
        out="横版引流图片/20260309.png",
        bg=(30, 44, 66),
        accent=(242, 171, 98),
    )
```

运行：

```bash
python generate_images.py
```

## 3. 质量检查

1. 手机预览下标题是否 1 秒可读。
2. 引流短句是否能独立表达收益。
3. 同一周配色不雷同，避免视觉疲劳。
4. 图片内是否无日期文字。
5. 是否避免“纯底色+单行字”的廉价感版式。
6. 是否符合 `V1 默认风格（爆款热榜风）` 的四段式版式。
