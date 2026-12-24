#!/usr/bin/env python3
"""
《认识自己》+《人生使用指南》+ 自然有机风 HTML 交付硬契约校验器（life-context-manual 交付闸门）

为什么需要本脚本：
大模型（尤其偏散文随笔风格的 Agent）在没有程序硬闸门时，极易将结构化心理学母版擅自改写成
意象化散文小标题、抹除理论透镜坐标、漏掉「双层同频人物原型」、缩水成短篇随笔，或忘记编译最终的
自然有机风（Organic Editorial）HTML 交互读本。

交付前必须运行（支持传入 2 份独立 Markdown 或 1 份含 `# 卷一` / `# 卷二` 的合编 Markdown）：
    python3 validate_deliverables.py "<认识自己.md>" "<人生使用指南.md>" --html "<合订读本.html>"
    # 或单文件双卷合编模式：
    python3 validate_deliverables.py "<认识你自己与人生使用指南-纯文本定稿.md>" --html "<合订读本.html>"

退出码为 0（输出 PASS）方可交付；退出码为 1 时必须按报错项逐条补齐后重跑。
纯 Python 3.9+ 标准库实现，零外部依赖。
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys


DOC1_REQUIRED_HEADINGS = [
    ("第一章（底层人格坐标）", re.compile(r"^##\s*(?:第?一章?)[、｜|：:\s].*人格坐标", re.M)),
    ("第二章（心智动力学与四重角色）", re.compile(r"^##\s*(?:第?二章?)[、｜|：:\s].*(?:心智动力学|四重角色)", re.M)),
    ("第三章（天赋引擎与能量经济学）", re.compile(r"^##\s*(?:第?三章?)[、｜|：:\s].*(?:天赋引擎|能量经济学)", re.M)),
    ("第四章（价值罗盘与生命主线）", re.compile(r"^##\s*(?:第?四章?)[、｜|：:\s].*(?:价值罗盘|生命主线)", re.M)),
    ("第五章（身心容受之窗与栖息地）", re.compile(r"^##\s*(?:第?五章?)[、｜|：:\s].*(?:容受之窗|栖息地|身心节律)", re.M)),
    ("第六章（跨时空同频人物原型镜像）", re.compile(r"^##\s*(?:第?六章?)[、｜|：:\s].*原型", re.M)),
]

DOC1_REQUIRED_CONCEPTS = [
    ("各章显性『> **基于以下理论**』题记栏（至少 4 处）", lambda t: len(re.findall(r">\s*\*\*(?:基于以下理论|理论透镜)\*\*", t)) >= 4),
    ("麦克亚当斯人格三层理论 / 大五连续谱 / 显示偏好", lambda t: ("三层" in t) and ("大五" in t or "连续谱" in t) and ("显示偏好" in t)),
    ("大脑四重角色（角色 1–4）对比表格与变革免疫透视", lambda t: ("角色 1" in t and "角色 4" in t) and ("变革免疫" in t or "改变免疫" in t)),
    ("真天赋护城河与高耗电『伪优势』剥离", lambda t: "伪优势" in t),
    ("神经容受之窗双分支（高唤醒 + 低唤醒）", lambda t: ("容受之窗" in t) and ("高唤醒" in t) and ("低唤醒" in t)),
    ("双层纯人格原型（『耳熟能详』款 + 『更加精确/解剖级』款）", lambda t: ("耳熟能详" in t) and ("更加精确" in t or "解剖级" in t)),
]

DOC2_REQUIRED_HEADINGS = [
    ("00｜一页抬头锚点卡", re.compile(r"^##\s*00[｜|、：:\s]一页抬头锚点卡", re.M)),
    ("第一章｜价值罗盘与未来三年奥德赛推演", re.compile(r"^##\s*(?:第一章|一)[｜|、：:\s]价值罗盘与未来三年奥德赛推演", re.M)),
    ("第二章｜天赋引擎与创造母法则", re.compile(r"^##\s*(?:第二章|二)[｜|、：:\s]天赋引擎与创造母法则", re.M)),
    ("第三章｜内在四重角色治理与三档身心状态机", re.compile(r"^##\s*(?:第三章|三)[｜|、：:\s]内在四重角色治理与三档身心状态机", re.M)),
    ("第四章｜关系哲学、协作接口与理想栖息地", re.compile(r"^##\s*(?:第四章|四)[｜|、：:\s]关系哲学、协作接口与理想栖息地", re.M)),
    ("尾章｜同频原型印章与致三年后的锚点信", re.compile(r"^##\s*尾章[｜|、：:\s]", re.M)),
]

DOC2_REQUIRED_CONCEPTS = [
    ("各章显性『> **基于以下方法**』题记栏（至少 4 处）", lambda t: len(re.findall(r">\s*\*\*(?:基于以下方法|方法底座)\*\*", t)) >= 4),
    ("00 抬头锚点卡四要素（一句话我是谁 / 人生主线游戏 / 三条最高运行公理 / 红色危险信号）", lambda t: all(k in t for k in ("一句话我是谁", "人生主线游戏", "最高运行公理", "红色危险信号"))),
    ("第一章价值裁决序位 + 不做清单 + 奥德赛三路径表（路径 A / 路径 B / 路径 C）", lambda t: all(k in t for k in ("裁决序位", "不做清单", "路径 A", "路径 B", "路径 C"))),
    ("第二章稀缺天赋三角 + 创造防呆母法则", lambda t: ("稀缺天赋" in t) and ("母法则" in t)),
    ("第三章四重角色调度 + ACT 思维钩子脱钩表 + 绿灯/黄灯/红灯三档状态机", lambda t: all(k in t for k in ("四重角色", "思维钩子", "绿灯", "黄灯")) and ("红灯" in t)),
    ("第四章高维契约 + 协作与安抚接口（Working & Loving API）+ 理想栖息地硬参数", lambda t: ("契约" in t) and ("Working & Loving API" in t or "协作与安抚接口" in t) and ("栖息地" in t)),
    ("尾章同频原型印章 + 致三年后的信", lambda t: ("原型印章" in t) and ("致 " in t or "致三年后" in t or "三年后" in t)),
]

ENDNOTE_CLUTTER_RE = re.compile(r"〔\d{2}(?:[、,，]\d{2})*〕|\[\^\d+\]")


def check_ordered_headings(text: str, spec: list[tuple[str, re.Pattern[str]]]) -> list[str]:
    errors: list[str] = []
    last_pos = -1
    last_label = ""
    for label, pattern in spec:
        match = pattern.search(text)
        if not match:
            errors.append(f"缺少强制章节标题：{label}（严禁改写为散文随笔小标题）")
            continue
        if match.start() < last_pos:
            errors.append(f"章节顺序错乱：{label} 出现在 {last_label} 之前")
        last_pos = match.start()
        last_label = label
    return errors


def check_tables(text: str, min_tables: int, doc_label: str) -> list[str]:
    table_seps = re.findall(r"^\|(?:\s*:?-{3,}:?\s*\|){2,}\s*$", text, re.M)
    if len(table_seps) < min_tables:
        return [f"{doc_label} 至少需要 {min_tables} 张结构化对比表格，当前仅检测到 {len(table_seps)} 张"]
    return []


def validate_html(html_path: Path) -> list[str]:
    errors: list[str] = []
    if not html_path.exists():
        return [f"未找到自然有机风 HTML 交付读本：{html_path}（请先运行 scripts/render_organic_html.py 生成）"]

    h = html_path.read_text(encoding="utf-8")
    if len(h) < 22000:
        errors.append(f"[HTML 读本] 文件体积过小（当前 {len(h)} 字符），疑似内容残缺。")
    if "<!DOCTYPE html>" not in h:
        errors.append("[HTML 读本] 缺少 <!DOCTYPE html> 声明。")
    if "--bg-canvas" not in h or "--accent-moss" not in h:
        errors.append("[HTML 读本] 缺少自然有机风（Organic Editorial）色彩设计 Token（严禁手写粗糙无样式或 AI 蓝紫渐变 HTML，请使用 scripts/render_organic_html.py 渲染）。")
    if 'id="vol-1"' not in h or 'id="vol-2"' not in h:
        errors.append("[HTML 读本] 缺少双卷容器（#vol-1 认识自己 / #vol-2 人生使用指南）。")
    h2_count = len(re.findall(r'<h2 class="chapter-h2"', h))
    if h2_count < 12:
        errors.append(f"[HTML 读本] 渲染后的章节卡片数不足（期望 ≥ 12 章，当前仅 {h2_count} 章）。")
    if 'class="lens-card"' not in h:
        errors.append("[HTML 读本] 缺少「基于以下理论 / 方法」题记卡片（.lens-card）。")
    if '<table class="organic-table">' not in h and 'class="viz-' not in h:
        errors.append("[HTML 读本] 缺少结构化表格或可视化组件渲染（.organic-table / .viz-*）。")
    if 'class="hl"' not in h:
        errors.append("[HTML 读本] 缺少核心结论荧光笔高亮（mark.hl），易读性不达标。")
    if 'class="book-3d"' not in h:
        errors.append("[HTML 读本] 页眉缺少内嵌立体书封组件（.book-3d），请使用最新 scripts/render_organic_html.py 渲染。")
    if re.search(r"(^|\n)##\s+", h) or "**" in re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", h):
        errors.append("[HTML 读本] 检测到未解析的原始 Markdown 语法残留（## 或 **）。")
    return errors


def split_combined_text(raw: str) -> tuple[str, str] | None:
    m1 = re.search(r"^#\s*(?:卷一|上篇|上卷)[｜|：:·\s]+.*$", raw, re.M)
    m2 = re.search(r"^#\s*(?:卷二|下篇|下卷)[｜|：:·\s]+.*$", raw, re.M)
    if not m1 or not m2 or m2.start() <= m1.start():
        return None
    return raw[m1.start() : m2.start()].strip(), raw[m2.start() :].strip()


def validate_texts(
    t1: str,
    t2: str,
    min_doc1_chars: int,
    min_doc2_chars: int,
    html_path: Path | None = None,
    md_only: bool = False,
) -> list[str]:
    errors: list[str] = []

    if len(t1) < min_doc1_chars:
        errors.append(
            f"文档一《认识自己》篇幅过短（当前 {len(t1)} 字符，最低要求 {min_doc1_chars} 字符）："
            "疑似取样过窄或退化为微观小品文，请补齐跨周期多维高密度分析。"
        )
    if len(t2) < min_doc2_chars:
        errors.append(
            f"文档二《人生使用指南》篇幅过短（当前 {len(t2)} 字符，最低要求 {min_doc2_chars} 字符）："
            "请按母版完整展开全部六大锚点模块。"
        )

    for label, err in [
        ("文档一《认识自己》", check_ordered_headings(t1, DOC1_REQUIRED_HEADINGS)),
        ("文档二《人生使用指南》", check_ordered_headings(t2, DOC2_REQUIRED_HEADINGS)),
    ]:
        for e in err:
            errors.append(f"[{label}] {e}")

    for desc, fn in DOC1_REQUIRED_CONCEPTS:
        if not fn(t1):
            errors.append(f"[文档一《认识自己》] 缺失核心高维模块或理论锚点：{desc}")

    for desc, fn in DOC2_REQUIRED_CONCEPTS:
        if not fn(t2):
            errors.append(f"[文档二《人生使用指南》] 缺失核心锚点结构：{desc}")

    errors.extend(check_tables(t1, 1, "文档一《认识自己》"))
    errors.extend(check_tables(t2, 2, "文档二《人生使用指南》"))

    for label, txt in [("文档一《认识自己》", t1), ("文档二《人生使用指南》", t2)]:
        clutter = ENDNOTE_CLUTTER_RE.findall(txt)
        if len(clutter) > 5:
            errors.append(
                f"[{label}] 检测到 {len(clutter)} 处段末论文编号（如〔01〕）："
                "主文严禁堆砌微观文献角标打断高维阅读气势（如需原始记录索引请单列独立附件）。"
            )

    if not md_only:
        if html_path is None:
            errors.append(
                "未传入 --html <合订读本.html>：本 Skill 强制要求调用 scripts/render_organic_html.py "
                "输出自然有机风 HTML 读本并一并校验（如仅调试 Markdown 请显式加 --md-only）。"
            )
        else:
            errors.extend(validate_html(html_path))

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="校验《认识自己》、《人生使用指南》及自然有机书封风 HTML 读本是否符合 life-context-manual 硬结构契约。"
    )
    parser.add_argument(
        "docs",
        nargs="+",
        help="传入 2 份独立 Markdown（认识自己.md 人生使用指南.md）或 1 份双卷合编 Markdown（含 # 卷一 / # 卷二）",
    )
    parser.add_argument("--html", default=None, help="由 render_organic_html.py 生成的自然有机风 HTML 文件路径（交付必选）")
    parser.add_argument("--md-only", action="store_true", help="仅校验 Markdown 底稿（调试用，正式交付禁用）")
    parser.add_argument("--min-doc1-chars", type=int, default=5500, help="卷一最低字符数（默认 5500）")
    parser.add_argument("--min-doc2-chars", type=int, default=5000, help="卷二最低字符数（默认 5000）")
    args = parser.parse_args()

    html_p = Path(args.html).expanduser().resolve() if args.html else None
    if len(args.docs) == 1:
        p = Path(args.docs[0]).expanduser().resolve()
        if not p.exists():
            print(f"FAIL: 未找到合编 Markdown 底稿：{p}", file=sys.stderr)
            return 1
        sp = split_combined_text(p.read_text(encoding="utf-8"))
        if sp is None:
            print("FAIL: 单文件校验模式下，Markdown 必须包含 `# 卷一｜...` 与 `# 卷二｜...` 一级分卷标题。", file=sys.stderr)
            return 1
        t1, t2 = sp
    elif len(args.docs) == 2:
        p1, p2 = Path(args.docs[0]).expanduser().resolve(), Path(args.docs[1]).expanduser().resolve()
        missing = [f"未找到文档：{pp}" for pp in (p1, p2) if not pp.exists()]
        if missing:
            for m in missing:
                print(f"FAIL: {m}", file=sys.stderr)
            return 1
        t1, t2 = p1.read_text(encoding="utf-8"), p2.read_text(encoding="utf-8")
    else:
        print("FAIL: 请传入 1 份双卷合编 Markdown 或 2 份独立 Markdown 文件。", file=sys.stderr)
        return 1

    errors = validate_texts(
        t1,
        t2,
        args.min_doc1_chars,
        args.min_doc2_chars,
        html_path=html_p,
        md_only=args.md_only,
    )

    if errors:
        print(f"FAIL: 交付结构硬契约校验未通过（共 {len(errors)} 项违规）：", file=sys.stderr)
        for idx, err in enumerate(errors, 1):
            print(f"  {idx}. {err}", file=sys.stderr)
        return 1

    if args.md_only:
        print("PASS: Markdown 底稿通过高维结构硬契约校验（注意：正式交付前仍须渲染并校验 --html）。")
    else:
        print("PASS: Markdown 底稿 + 自然有机立体书封 HTML 读本全部通过 life-context-manual 硬契约校验。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
