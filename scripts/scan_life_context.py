#!/usr/bin/env python3
"""
人生上下文净室语料预检脚本（life-context-manual 配套工具）

只读扫描一个或多个本地个人资料文件夹/导出文档（笔记、日记、聊天转写等），输出确定性预检报告：
  1. 将一手亲历记录与次生噪声物理分离（旧报告 != 一手证据）：
     - duplicate：完全或归一化重复文档（如同步块副本、备份重名稿）
     - ai_contaminated：过往 AI 生成的分析报告、旧性格说明书（严格列入禁读清单防锚定）
     - clipping_or_quote：网页剪藏、书签链接合集、大段书摘（仅用于“宣称偏好 vs 行动偏好”差值审计）
  2. 按年份生成一手记录容量波次表，自动标记记录密度异常飙升年份（防范“痛苦期写字多”的幸存者偏差）。
  3. 标记含多说话人对话特征的文件（防范张冠李戴串音）并统计本地敏感隐私格式出现次数（绝不打印敏感明文）。

纯 Python 3.9+ 标准库实现，零第三方依赖、零联网、对目标目录完全只读。
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import sys
from typing import Any

SUPPORTED_EXTENSIONS = {
    ".md",
    ".markdown",
    ".txt",
    ".json",
    ".jsonl",
    ".csv",
    ".html",
    ".htm",
}

DEFAULT_IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".obsidian",
    ".trash",
    "trash",
    "archive",
    "_archive",
    "__archive__",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    "life-context-manual",
    "01-life-context-manual",
}

MAX_FILE_BYTES = 10 * 1024 * 1024  # 单文件 10 MB 安全上限

AI_REPORT_TITLE_PATTERNS = [
    re.compile(r"(ai\s*生成|deep\s*research|人格(架构|分析|深剖)|人生使用(手册|指南|说明书))", re.I),
    re.compile(r"(mbti\s*(分析|报告)|四维.*说明书|个人全景|个人画像报告)", re.I),
]

AI_BODY_MARKERS = [
    re.compile(r"(as an ai language model|作为一个人工智能|以下是为您生成的|根据您提供的.*分析报告)", re.I),
    re.compile(r"(##\s*一页抬头锚点卡|##\s*00[｜|].*锚点|同频原型印章|麦克亚当斯三层人格)", re.I),
]

CLIPPING_MARKERS = [
    re.compile(r"(原文链接|来源[:：]\s*https?://|clipped from|saved from|摘录自|读书笔记[:：]\s*《)", re.I),
]

URL_RE = re.compile(r"https?://[^\s)>\]]+")
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
YEAR_IN_TEXT_RE = re.compile(r"(?<!\d)(20[0-3]\d)[-/年.]?(0[1-9]|1[0-2])?")
FRONTMATTER_DATE_RE = re.compile(
    r"^(?:date|created|created_at|updated|time|创建时间|日期)\s*[:：]\s*['\"]?(20[0-3]\d)",
    re.I | re.M,
)

MULTI_SPEAKER_PATTERNS = [
    re.compile(r"^\s*(speaker\s*\d+|说话人\s*\d+|发言人\s*\d+)\s*[:：]", re.I | re.M),
    re.compile(r"^\s*\[\d{1,2}:\d{2}(?::\d{2})?\]\s*[^:\n]{1,20}[:：]", re.M),
    re.compile(r'"speaker_map"\s*:', re.I),
]

PII_PATTERNS = {
    "邮箱地址": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "手机号": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "身份证号": re.compile(r"(?<!\d)[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)"),
    "API密钥前缀": re.compile(r"\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
}


def strip_frontmatter(text: str) -> tuple[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return "", text
    return match.group(1), text[match.end() :]


def normalize_for_dedup(body: str) -> str:
    return re.sub(r"\s+", " ", body).strip().lower()


def extract_year(path: Path, frontmatter: str, body_head: str) -> tuple[str, str]:
    """优先从元数据、路径和正文首部提取年份，最后回退到文件系统修改时间。"""
    if frontmatter:
        m = FRONTMATTER_DATE_RE.search(frontmatter)
        if m:
            return m.group(1), "frontmatter"

    for part in reversed(path.parts):
        m = YEAR_IN_TEXT_RE.search(part)
        if m:
            year = int(m.group(1))
            if 2000 <= year <= datetime.now().year + 1:
                return str(year), "path"

    m = YEAR_IN_TEXT_RE.search(body_head[:600])
    if m:
        year = int(m.group(1))
        if 2000 <= year <= datetime.now().year + 1:
            return str(year), "content_header"

    try:
        mtime_year = datetime.fromtimestamp(path.stat().st_mtime).year
        return str(mtime_year), "filesystem_mtime"
    except OSError:
        return "unknown", "unknown"


def classify_document(path: Path, frontmatter: str, body: str) -> tuple[str, str]:
    """将非空文本归入净室四分桶。"""
    rel_str = str(path)
    for pat in AI_REPORT_TITLE_PATTERNS:
        if pat.search(path.name):
            return "ai_contaminated", "文件名命中旧AI分析报告特征"

    if frontmatter and re.search(r"(ai[-_ ]?generated|source\s*:\s*ai|类别\s*[:：]\s*AI生成)", frontmatter, re.I):
        return "ai_contaminated", "Frontmatter标记为AI生成"

    head_sample = body[:4000]
    ai_hits = sum(1 for pat in AI_BODY_MARKERS if pat.search(head_sample))
    if ai_hits >= 1 and len(body) > 1500:
        return "ai_contaminated", "正文命中既有性格分析/使用指南结构特征"

    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines:
        return "empty", "无有效正文行"

    url_count = len(URL_RE.findall(body))
    quote_lines = sum(1 for ln in lines if ln.startswith(">"))
    clip_marker = any(pat.search(head_sample) for pat in CLIPPING_MARKERS)

    if clip_marker or (len(lines) >= 6 and quote_lines / len(lines) > 0.55):
        return "clipping_or_quote", "高比例引用块或剪藏来源标记"
    if url_count >= 5 and (len(body) / max(url_count, 1)) < 140:
        return "clipping_or_quote", "高密度链接书签页"

    if any(seg.lower() in {"clippings", "bookmarks", "收藏", "剪藏", "摘录"} for seg in path.parts):
        return "clipping_or_quote", f"目录路径提示剪藏:{rel_str}"

    return "first_hand", "一手个人真实记录"


def iter_candidate_files(inputs: list[Path], extra_ignore_dirs: set[str]) -> list[Path]:
    ignore_lower = {d.lower() for d in (DEFAULT_IGNORE_DIRS | extra_ignore_dirs)}
    discovered: list[Path] = []

    for target in inputs:
        if not target.exists():
            continue
        if target.is_file():
            if target.suffix.lower() in SUPPORTED_EXTENSIONS:
                discovered.append(target)
            continue

        for root, dirs, files in os.walk(target):
            dirs[:] = [
                d
                for d in dirs
                if d.lower() not in ignore_lower and not d.startswith(".")
            ]
            root_path = Path(root)
            for fname in sorted(files):
                if fname.startswith("."):
                    continue
                fpath = root_path / fname
                if fpath.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                try:
                    if fpath.stat().st_size > MAX_FILE_BYTES:
                        continue
                except OSError:
                    continue
                discovered.append(fpath)
    return discovered


def scan_corpus(inputs: list[Path], extra_ignore_dirs: set[str], sample_limit: int = 15) -> dict[str, Any]:
    files = iter_candidate_files(inputs, extra_ignore_dirs)
    seen_hashes: dict[str, str] = {}

    bucket_counts: Counter[str] = Counter()
    bucket_chars: Counter[str] = Counter()
    yearly_docs: Counter[str] = Counter()
    yearly_chars: Counter[str] = Counter()
    yearly_lengths: defaultdict[str, list[int]] = defaultdict(list)
    year_source_counts: Counter[str] = Counter()

    quarantined_ai_files: list[str] = []
    clipping_samples: list[str] = []
    multi_speaker_files: list[str] = []
    pii_counts: Counter[str] = Counter()
    first_hand_by_year_samples: defaultdict[str, list[str]] = defaultdict(list)

    for fpath in files:
        try:
            raw = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            bucket_counts["unreadable"] += 1
            continue

        frontmatter, body = strip_frontmatter(raw)
        norm = normalize_for_dedup(body)
        if len(norm) < 10:
            bucket_counts["empty_or_tiny"] += 1
            continue

        digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
        if digest in seen_hashes:
            bucket_counts["duplicate"] += 1
            bucket_chars["duplicate"] += len(body)
            continue
        seen_hashes[digest] = str(fpath)

        bucket, _reason = classify_document(fpath, frontmatter, body)
        bucket_counts[bucket] += 1
        bucket_chars[bucket] += len(body)

        for pii_name, pat in PII_PATTERNS.items():
            matches = pat.findall(body)
            if matches:
                pii_counts[pii_name] += len(matches)

        if any(pat.search(body[:8000]) for pat in MULTI_SPEAKER_PATTERNS):
            if len(multi_speaker_files) < sample_limit:
                multi_speaker_files.append(str(fpath))

        if bucket == "ai_contaminated":
            if len(quarantined_ai_files) < sample_limit * 2:
                quarantined_ai_files.append(str(fpath))
            continue

        if bucket == "clipping_or_quote":
            if len(clipping_samples) < sample_limit:
                clipping_samples.append(str(fpath))
            continue

        if bucket == "first_hand":
            year, y_src = extract_year(fpath, frontmatter, body)
            year_source_counts[y_src] += 1
            yearly_docs[year] += 1
            yearly_chars[year] += len(body)
            yearly_lengths[year].append(len(body))
            if len(first_hand_by_year_samples[year]) < 5:
                first_hand_by_year_samples[year].append(str(fpath))

    known_year_chars = [c for y, c in yearly_chars.items() if y != "unknown" and c > 0]
    median_annual_chars = statistics.median(known_year_chars) if known_year_chars else 0

    yearly_waves: list[dict[str, Any]] = []
    density_warnings: list[str] = []
    for year in sorted(yearly_docs.keys()):
        chars = yearly_chars[year]
        docs = yearly_docs[year]
        med_len = int(statistics.median(yearly_lengths[year])) if yearly_lengths[year] else 0
        ratio = round(chars / median_annual_chars, 2) if (median_annual_chars > 0 and year != "unknown") else None
        spike = bool(ratio is not None and ratio >= 2.5 and len(known_year_chars) >= 3)
        if spike:
            density_warnings.append(
                f"{year} 年：记录字数为历年中位数的 {ratio} 倍（{docs} 篇，{chars:,} 字）。"
                "请警惕低谷/动荡期倾诉密度飙升带来的幸存者偏差，按跨年波次归一化判断。"
            )
        yearly_waves.append(
            {
                "year": year,
                "first_hand_docs": docs,
                "first_hand_chars": chars,
                "median_doc_chars": med_len,
                "ratio_vs_annual_median": ratio,
                "density_spike_warning": spike,
                "sample_paths": first_hand_by_year_samples[year],
            }
        )

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scanned_inputs": [str(p) for p in inputs],
        "total_candidate_files": len(files),
        "triage_summary": {
            bucket: {
                "files": bucket_counts[bucket],
                "chars": bucket_chars[bucket],
            }
            for bucket in sorted(bucket_counts.keys())
        },
        "year_extraction_sources": dict(year_source_counts),
        "yearly_first_hand_waves": yearly_waves,
        "recording_bias_warnings": density_warnings,
        "quarantined_ai_report_paths": quarantined_ai_files,
        "clipping_and_bookmark_sample_paths": clipping_samples,
        "multi_speaker_sample_paths": multi_speaker_files,
        "local_pii_pattern_counts": dict(pii_counts),
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = [
        "# 人生上下文净室语料预检报告",
        "",
        f"- 扫描时间：`{report['generated_at']}`",
        f"- 扫描候选文本文件总数：`{report['total_candidate_files']:,}`",
        "",
        "## 1. 净室去噪分桶（`旧报告 != 一手证据`）",
        "",
        "| 分桶类别 | 文件数 | 总字数 | 分析处置规则 |",
        "|---|---:|---:|---|",
    ]
    handling = {
        "first_hand": "一手真实经历与行为核心证据",
        "clipping_or_quote": "第三方剪藏/书摘：仅用于「宣称偏好 vs 实际行动」差值审计",
        "ai_contaminated": "物理隔离禁读：防止被既有 AI 分析报告或旧标签锚定",
        "duplicate": "已自动去重（同步块副本或重复备份）",
        "empty_or_tiny": "已跳过（不足 10 个有效字符）",
        "unreadable": "已跳过（编码或读取异常）",
    }
    for bucket, stats in report["triage_summary"].items():
        lines.append(
            f"| `{bucket}` | {stats['files']:,} | {stats['chars']:,} | {handling.get(bucket, '按需核查')} |"
        )

    lines.extend(
        [
            "",
            "## 2. 历年一手记录波次分布（防低谷期记录幸存者偏差）",
            "",
            "| 年份 | 一手文档数 | 一手总字数 | 单篇中位字数 | 相对历年中位倍数 | 密度预警 |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for w in report["yearly_first_hand_waves"]:
        ratio_str = f"{w['ratio_vs_annual_median']}x" if w["ratio_vs_annual_median"] is not None else "-"
        flag_str = "密度激增 (>=2.5x)" if w["density_spike_warning"] else "正常"
        lines.append(
            f"| `{w['year']}` | {w['first_hand_docs']:,} | {w['first_hand_chars']:,} | "
            f"{w['median_doc_chars']:,} | {ratio_str} | {flag_str} |"
        )

    if report["recording_bias_warnings"]:
        lines.extend(["", "### 记录密度偏误校准提醒"])
        for msg in report["recording_bias_warnings"]:
            lines.append(f"- {msg}")

    if report["quarantined_ai_report_paths"]:
        lines.extend(
            [
                "",
                "## 3. 已隔离禁读的既有 AI 报告 / 旧分析文件（严禁读取引用）",
            ]
        )
        for p in report["quarantined_ai_report_paths"]:
            lines.append(f"- `{p}`")

    if report["multi_speaker_sample_paths"]:
        lines.extend(
            [
                "",
                "## 4. 检测到多说话人对话记录（引用前须核实说话人归属）",
            ]
        )
        for p in report["multi_speaker_sample_paths"]:
            lines.append(f"- `{p}`")

    if report["local_pii_pattern_counts"]:
        lines.extend(
            [
                "",
                "## 5. 本地敏感隐私格式计数（仅统计次数，不打印明文）",
            ]
        )
        for k, v in report["local_pii_pattern_counts"].items():
            lines.append(f"- `{k}`：{v:,} 处")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="对本地个人历史记录文件夹执行零联网净室去噪与跨年波次预检。"
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="一个或多个待扫描的本地文件夹或文本文件路径（只读）。",
    )
    parser.add_argument(
        "--ignore-dir",
        action="append",
        default=[],
        help="额外跳过的目录名（可重复指定）。",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="标准输出格式（默认：markdown）。",
    )
    parser.add_argument(
        "--output",
        help="可选：将完整 JSON 预检结果保存至指定路径。",
    )
    args = parser.parse_args()

    input_paths = [Path(p).expanduser().resolve() for p in args.inputs]
    missing = [str(p) for p in input_paths if not p.exists()]
    if missing:
        print(f"错误：未找到输入路径：{', '.join(missing)}", file=sys.stderr)
        return 1

    report = scan_corpus(input_paths, set(args.ignore_dir))

    if args.output:
        out_path = Path(args.output).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
