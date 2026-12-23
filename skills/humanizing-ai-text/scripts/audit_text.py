#!/usr/bin/env python3
"""Deterministic auditor for humanizing-ai-text (zh-TW).

Zero external dependencies (Python 3.8+ stdlib only).
Checks Tier 1 Mainland terms, AI structural cliches, punctuation/quote errors,
L8-10 hard formatting bans, Tier 2 contextual terms, weak buzzwords,
pangu spacing, em-dash density, Burstiness (CV & Fano factor), and length loss.

Exit code:
  0 -> errors == 0 (warnings allowed)
  1 -> errors > 0 (must revise and re-run)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

# Tier 1: Unambiguous Mainland Chinese terms -> Taiwan suggestions
TIER1_CN_TERMS: dict[str, str] = {
    # Software & Engineering
    "軟件": "軟體",
    "硬件": "硬體",
    "視頻": "影片",
    "音頻": "音訊",
    "質量": "品質",
    "信息": "資訊",
    "數據庫": "資料庫",
    "服務器": "伺服器",
    "代碼": "程式碼",
    "內存": "記憶體",
    "緩存": "快取",
    "調試": "除錯",
    "接口": "介面",
    "交互": "互動",
    "鏈接": "連結",
    "默認": "預設",
    "打印": "列印",
    "屏幕": "螢幕",
    "鼠標": "滑鼠",
    "文件夾": "資料夾",
    "編程": "程式設計",
    "程序員": "工程師／程式設計師",
    "算法": "演算法",
    "博客": "部落格",
    "郵箱": "信箱",
    "登錄": "登入",
    "賬號": "帳號",
    "激活": "啟用",
    "兼容": "相容",
    "帶寬": "頻寬",
    "分辨率": "解析度",
    "集成": "整合",
    "調用": "呼叫",
    "回調": "回呼",
    "進程": "程序",
    "線程": "執行緒",
    "異步": "非同步",
    "客戶端": "用戶端",
    "在線": "線上",
    "硬盤": "硬碟",
    "網盤": "雲端硬碟",
    "截屏": "截圖",
    "刷新": "重新整理",
    "克隆": "複製／clone",
    # Business & Workplace
    "水平": "水準",
    "反饋": "回饋",
    "渠道": "管道",
    "抓手": "切入點／著力點",
    "復盤": "回顧／檢討",
    "賦能": "協助／強化／支援",
    "沉澱": "累積／整理保存",
    "拉通": "串聯／確認共識",
    "用戶體驗": "使用者體驗",
    "落地實施": "實際導入／上線執行",
    "方法論": "做法／流程／框架",
    "痛點抓手": "關鍵問題／解決切入點",
    "降本增效": "降低成本並縮短工時",
    "商業閉環": "完整商業流程／獲利循環",
    "生態圈": "生態系",
    "網絡": "網路",
    # Daily & Social
    "小伙伴": "夥伴／大家",
    "性價比": "CP 值／划算程度",
    "接地氣": "生活化／貼近現場",
    "干貨": "精華／實戰內容",
    "走心": "用心",
    "靠譜": "可靠／穩當",
    "內卷": "惡性競爭",
    "早上好": "早安",
    "晚上好": "晚安",
    "給力": "好用／強大／可靠",
    "氛圍感": "氣氛／氛圍",
    "立馬": "立刻／馬上",
    "挺好的": "蠻好的／不錯",
    "特別棒": "很好／不錯",
    "咱們": "我們",
}

# Legitimate Taiwan contextual exclusions (prefix or suffix patterns near match)
TIER1_PREFIX_EXCLUSIONS: dict[str, tuple[str, ...]] = {
    "代碼": (
        "錯誤", "狀態", "銀行", "股票", "產品", "國家", "地區",
        "郵遞", "驗證", "折扣", "優惠", "語言", "幣別", "機場",
        "機構", "部門", "科目", "貨幣", "交易", "專案", "語系",
    ),
    "質量": ("原子", "分子", "莫耳", "總", "體積", "物理"),
    "水平": ("垂直與", "垂直及", "保持", "呈現"),
    "進程": ("歷史", "時代", "發展", "談判"),
}

TIER1_SUFFIX_EXCLUSIONS: dict[str, tuple[str, ...]] = {
    "在線": ("上", "下"),
    "水平": ("線", "儀", "面", "軸", "方向", "捲尺", "投影", "移動", "對齊", "置中"),
    "質量": ("數", "守恆", "中心", "分析"),
    "沉澱": ("物", "池", "槽"),
    "代碼": ("表", "化"),
}

TIER2_CONTEXT_TERMS: dict[str, str] = {
    "優化": "工程效能/SQL 優化可保留；行政流程建議改「改善」",
    "數據": "統計/分析可保留；一般資料或資料庫請改「資料/資料庫」",
    "項目": "條目清單可保留；project 請改「專案」",
    "場景": "3D/系統架構可保留；日常請改「情境/情況」",
    "通過": "審核結果可保留；through 請改「透過」",
    "聯繫": "正式公文偶用；日常建議改「聯絡」",
    "閉環": "控制系統可保留；管理口號建議改寫為具體流程",
    "對齊": "UI/排版/幾何可保留；會議溝通建議改「確認理解一致」",
}

AI_WEAK_BUZZWORDS: tuple[str, ...] = (
    "至關重要",
    "深入探討",
    "此外",
    "致力於",
    "突顯",
    "彰顯",
    "無縫",
    "充滿活力",
    "寶貴的",
    "關鍵性的",
    "底層邏輯",
    "顆粒度",
)

AI_CLICHE_PATTERNS: list[tuple[str, str, int]] = [
    (
        "否定式排比",
        r"不僅僅?是.{1,30}?(?:更是|而是)|不只是.{1,30}?(?:更是|而是)",
        0,
    ),
    (
        "宣告式八股總結或填充",
        r"總結來說|綜上所述|總而言之|在此背景下|未來的挑戰與展望|值得深思的是|值得一提的是|值得注意的是|重要的是要理解|不可否認的是|毫無疑問",
        0,
    ),
    (
        "共用交流痕跡",
        r"希望這(?:份|篇|個)?[^。\n]{0,12}?對你有幫助|如果有任何問題，?歡迎隨時|作為一個\s*AI|身為一個人類作者",
        re.IGNORECASE,
    ),
    (
        "英文高倍數 AI 指紋",
        r"\b(?:delve|delving|tapestry|multifaceted|pivotal|paramount)\b|it is worth noting|in today'?s digital age|\bin conclusion\b|\bto summarize\b",
        re.IGNORECASE,
    ),
]

FORMULAIC_OPENING_RE = re.compile(
    r"^(?:老實說|老實講|坦白說|坦白講|說真的|說白了|嘿[！!,，\s])"
)

CJK = r"\u4e00-\u9fff\u3400-\u4dbf"
SMART_QUOTE_RE = re.compile(r"[“”]")
ZH_STRAIGHT_QUOTE_RE = re.compile(rf'"[^"\n]*[{CJK}][^"\n]*"')
HALFWIDTH_PUNCT_RE = re.compile(rf"[{CJK}][,;:!?]|[,;:!?][{CJK}]")
PANGU_MISSING_RE = re.compile(rf"[{CJK}][A-Za-z0-9]|[A-Za-z0-9][{CJK}]")
EM_DASH_RE = re.compile(r"——|—")

BOLD_RE = re.compile(r"\*\*[^*\n]+\*\*|__[^_\n]+__")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
EMOJI_RE = re.compile(
    r"["
    r"\U0001F300-\U0001FAFF"
    r"\U00002600-\U000027BF"
    r"\U0000231A-\U0000231B"
    r"\U000023E9-\U000023F3"
    r"\U000023F8-\U000023FA"
    r"\u2B50\u2B55"
    r"]"
)

MD_LINK_TARGET_RE = re.compile(r"\]\([^)\n]+\)")
URL_RE = re.compile(r"https?://[^\s)\]>]+")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def _blank_out(match: re.Match[str]) -> str:
    """Replace matched span with spaces, preserving newlines."""
    s = match.group(0)
    return "".join("\n" if ch == "\n" else " " for ch in s)


def mask_non_prose(text: str) -> str:
    """Mask YAML frontmatter, fenced code blocks, inline code, URLs, and link targets.

    Preserves exact line count and character offsets for accurate line reporting.
    """
    lines = text.splitlines(keepends=True)
    masked_lines: list[str] = []
    in_fence = False
    in_frontmatter = False
    fence_marker = ""

    for idx, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if idx == 0 and stripped == "---":
            in_frontmatter = True
            masked_lines.append(re.sub(r"[^\n]", " ", raw_line))
            continue
        if in_frontmatter:
            masked_lines.append(re.sub(r"[^\n]", " ", raw_line))
            if stripped == "---":
                in_frontmatter = False
            continue

        fence_match = re.match(r"^\s*(`{3,}|~{3,})", raw_line)
        if fence_match:
            marker = fence_match.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = ""
            masked_lines.append(re.sub(r"[^\n]", " ", raw_line))
            continue

        if in_fence:
            masked_lines.append(re.sub(r"[^\n]", " ", raw_line))
            continue

        # Preserve markdown link display text while blanking target URL
        line = MD_LINK_TARGET_RE.sub(
            lambda m: "](" + " " * (len(m.group(0)) - 3) + ")", raw_line
        )
        line = URL_RE.sub(_blank_out, line)
        line = INLINE_CODE_RE.sub(_blank_out, line)
        masked_lines.append(line)

    return "".join(masked_lines)


def _is_excluded_tier1(term: str, line: str, start: int, end: int) -> bool:
    prefix = line[max(0, start - 4) : start]
    suffix = line[end : min(len(line), end + 4)]
    for ex in TIER1_PREFIX_EXCLUSIONS.get(term, ()):
        if prefix.endswith(ex):
            return True
    for ex in TIER1_SUFFIX_EXCLUSIONS.get(term, ()):
        if suffix.startswith(ex):
            return True
    return False


def _net_char_count(masked_text: str) -> int:
    return len(re.sub(r"\s+", "", masked_text))


def compute_burstiness(masked_text: str) -> dict[str, Any]:
    cleaned_lines: list[str] = []
    for line in masked_text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#") or re.match(r"^[-*_]{3,}$", s):
            continue
        s = re.sub(r"^>\s*", "", s)
        s = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", s)
        s = s.replace("**", "").replace("__", "")
        cleaned_lines.append(s)

    joined = "\n".join(cleaned_lines)
    # Replace ellipses so they don't split sentences awkwardly
    joined = re.sub(r"\.{2,}|…+", " ", joined)
    raw_sentences = re.split(r"[。！？!?\n]+|(?<!\d)\.(?!\d)", joined)

    lengths: list[int] = []
    short_le5 = 0
    for seg in raw_sentences:
        compact = re.sub(r"[\s，,；;：:「」『』（）()【】\[\]\"'—–\-]+", "", seg)
        if len(compact) >= 2:
            lengths.append(len(compact))
            if len(compact) <= 5:
                short_le5 += 1

    n = len(lengths)
    if n == 0:
        return {
            "sentence_count": 0,
            "mean_len": 0.0,
            "std_len": 0.0,
            "cv": 0.0,
            "fano_factor": 0.0,
            "short_ratio_le5": 0.0,
        }

    mean = sum(lengths) / n
    var = sum((x - mean) ** 2 for x in lengths) / n
    std = math.sqrt(var)
    cv = std / mean if mean > 0 else 0.0
    fano = var / mean if mean > 0 else 0.0
    return {
        "sentence_count": n,
        "mean_len": round(mean, 2),
        "std_len": round(std, 2),
        "cv": round(cv, 3),
        "fano_factor": round(fano, 2),
        "short_ratio_le5": round(short_le5 / n, 3),
    }


def audit_text(
    text: str,
    level: int = 5,
    orig_chars: int | None = None,
) -> dict[str, Any]:
    masked = mask_non_prose(text)
    lines = masked.splitlines()
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    sorted_tier1 = sorted(TIER1_CN_TERMS.keys(), key=len, reverse=True)
    tier1_pattern = re.compile("|".join(re.escape(k) for k in sorted_tier1))

    # Line-by-line deterministic checks
    for lineno, line in enumerate(lines, start=1):
        # 1. Tier 1 CN terms
        for m in tier1_pattern.finditer(line):
            term = m.group(0)
            if _is_excluded_tier1(term, line, m.start(), m.end()):
                continue
            errors.append(
                {
                    "rule": "tier1_cn_terms",
                    "line": lineno,
                    "match": term,
                    "message": f"中國用語「{term}」→ 建議改為「{TIER1_CN_TERMS[term]}」",
                }
            )

        # 2. AI structural cliches
        for label, pat, flags in AI_CLICHE_PATTERNS:
            for m in re.finditer(pat, line, flags):
                errors.append(
                    {
                        "rule": "ai_structural_cliches",
                        "line": lineno,
                        "match": m.group(0),
                        "message": f"{label}：「{m.group(0)}」",
                    }
                )

        # 3. Formulaic pseudo-human openings (paragraph / line start)
        stripped = line.lstrip("> ").strip()
        if stripped:
            om = FORMULAIC_OPENING_RE.match(stripped)
            if om:
                errors.append(
                    {
                        "rule": "ai_structural_cliches",
                        "line": lineno,
                        "match": om.group(0),
                        "message": f"公式化偽人味起手式：「{om.group(0)}」",
                    }
                )

        # 4. Punctuation & Quote errors
        if SMART_QUOTE_RE.search(line):
            errors.append(
                {
                    "rule": "punctuation_errors",
                    "line": lineno,
                    "match": "“/”",
                    "message": "偵測到彎引號，繁體中文請統一使用「」或『』",
                }
            )
        for m in ZH_STRAIGHT_QUOTE_RE.finditer(line):
            errors.append(
                {
                    "rule": "punctuation_errors",
                    "line": lineno,
                    "match": m.group(0),
                    "message": f"中文段落使用直雙引號：{m.group(0)}（請改用「」）",
                }
            )
        for m in HALFWIDTH_PUNCT_RE.finditer(line):
            errors.append(
                {
                    "rule": "punctuation_errors",
                    "line": lineno,
                    "match": m.group(0),
                    "message": f"中文緊鄰半形標點：「{m.group(0)}」（請改全形標點）",
                }
            )

        # 5. L8-10 hard formatting bans
        if level >= 8:
            for m in BOLD_RE.finditer(line):
                errors.append(
                    {
                        "rule": "spectrum_hard_rules",
                        "line": lineno,
                        "match": m.group(0),
                        "message": f"Level {level} 嚴禁粗體強調：{m.group(0)}",
                    }
                )
            if LIST_ITEM_RE.match(line) and not re.match(r"^\s*---+\s*$", line):
                errors.append(
                    {
                        "rule": "spectrum_hard_rules",
                        "line": lineno,
                        "match": line.strip()[:30],
                        "message": f"Level {level} 嚴禁垂直條列清單，請改為自然段落",
                    }
                )
            emojis = EMOJI_RE.findall(line)
            if emojis:
                errors.append(
                    {
                        "rule": "spectrum_hard_rules",
                        "line": lineno,
                        "match": "".join(dict.fromkeys(emojis)),
                        "message": f"Level {level} 嚴禁 Emoji 符號：{''.join(dict.fromkeys(emojis))}",
                    }
                )

        # Warnings: Tier 2 context terms (skip '數據' when already matched as '數據庫')
        for term, note in TIER2_CONTEXT_TERMS.items():
            if term == "數據":
                if re.search(r"數據(?!庫)", line):
                    warnings.append(
                        {
                            "rule": "tier2_context_terms",
                            "line": lineno,
                            "match": term,
                            "message": f"語境判斷詞「{term}」：{note}",
                        }
                    )
            elif term in line:
                warnings.append(
                    {
                        "rule": "tier2_context_terms",
                        "line": lineno,
                        "match": term,
                        "message": f"語境判斷詞「{term}」：{note}",
                    }
                )

        # Warnings: Weak AI buzzwords
        for word in AI_WEAK_BUZZWORDS:
            if word in line:
                warnings.append(
                    {
                        "rule": "ai_weak_buzzwords",
                        "line": lineno,
                        "match": word,
                        "message": f"高頻 AI 虛詞「{word}」，建議改寫為具體敘述或刪除",
                    }
                )

    # Global Warning: Pangu spacing
    pangu_samples: list[str] = []
    pangu_total = 0
    for lineno, line in enumerate(lines, start=1):
        for m in PANGU_MISSING_RE.finditer(line):
            pangu_total += 1
            if len(pangu_samples) < 5:
                s = max(0, m.start() - 2)
                e = min(len(line), m.end() + 2)
                pangu_samples.append(f"L{lineno}:{line[s:e].strip()}")
    if pangu_total > 0:
        warnings.append(
            {
                "rule": "pangu_spacing",
                "line": None,
                "match": f"{pangu_total} 處",
                "message": f"中英數間疑似缺少半形空白（共 {pangu_total} 處，範例：{', '.join(pangu_samples)}）",
            }
        )

    # Global Warning: Em-dash overuse (per 500 net chars >= 3)
    net_chars = _net_char_count(masked)
    em_dash_count = len(EM_DASH_RE.findall(masked))
    em_dash_threshold = max(3, int(math.ceil((net_chars / 500.0) * 3))) if net_chars > 0 else 3
    if em_dash_count >= 3 and em_dash_count >= em_dash_threshold:
        warnings.append(
            {
                "rule": "em_dash_overuse",
                "line": None,
                "match": f"{em_dash_count} 次",
                "message": f"破折號密度偏高（共 {em_dash_count} 次 / {net_chars} 字），建議改用冒號、括號或句號",
            }
        )

    # Global Warning: Burstiness
    burstiness = compute_burstiness(masked)
    if burstiness["sentence_count"] >= 5 and burstiness["cv"] < 0.30:
        warnings.append(
            {
                "rule": "burstiness",
                "line": None,
                "match": f"CV={burstiness['cv']}",
                "message": f"句長變化偏低（CV={burstiness['cv']} < 0.30），讀起來可能過於均勻平緩",
            }
        )
    if (
        level >= 4
        and burstiness["sentence_count"] >= 4
        and burstiness["short_ratio_le5"] > 0.50
    ):
        warnings.append(
            {
                "rule": "burstiness",
                "line": None,
                "match": f"short_ratio={burstiness['short_ratio_le5']}",
                "message": f"超過 50% 句子 ≤ 5 字（{int(burstiness['short_ratio_le5']*100)}%），疑過度切碎成電報體",
            }
        )

    # Global Warning: L1-3 structure check
    if level <= 3 and net_chars > 200:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", masked) if p.strip()]
        if paragraphs:
            first_para = paragraphs[0]
            first_net = len(re.sub(r"\s+", "", first_para))
            has_heading_or_list = bool(
                re.match(r"^(?:#|[-*+]|\d+\.)", first_para)
            )
            if first_net > 120 and not has_heading_or_list:
                warnings.append(
                    {
                        "rule": "l1_3_structure",
                        "line": 1,
                        "match": f"首段 {first_net} 字",
                        "message": f"Level {level} 效率派建議開頭直切行動，首段目前 {first_net} 字且無標題/條列",
                    }
                )

    # Global Warning: Length shrinkage for long texts
    if orig_chars is not None and orig_chars >= 800:
        ratio = net_chars / orig_chars if orig_chars > 0 else 1.0
        if ratio < 0.80:
            warnings.append(
                {
                    "rule": "length_shrinkage",
                    "line": None,
                    "match": f"{net_chars}/{orig_chars} ({ratio:.1%})",
                    "message": f"長文防縮水警告：輸出淨字數 {net_chars} 少於原稿 {orig_chars} 的 80%（{ratio:.1%}）",
                }
            )

    return {
        "level": level,
        "net_chars": net_chars,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "passed": len(errors) == 0,
        "burstiness": burstiness,
        "errors": errors,
        "warnings": warnings,
    }


def format_report_text(result: dict[str, Any]) -> str:
    b = result["burstiness"]
    status = "PASS" if result["passed"] else "FAIL"
    out = [
        f"=== humanizing-ai-text Audit [{status}] (Level {result['level']}) ===",
        f"Net chars: {result['net_chars']} | Errors: {result['error_count']} | Warnings: {result['warning_count']}",
        (
            f"Burstiness: sentences={b['sentence_count']}, mean={b['mean_len']}, "
            f"std={b['std_len']}, CV={b['cv']}, Fano={b['fano_factor']}, "
            f"short(<=5)={b['short_ratio_le5']:.1%}"
        ),
    ]
    if result["errors"]:
        out.append("\n[ERRORS — 必須修正並重跑]")
        for e in result["errors"]:
            loc = f"L{e['line']}" if e["line"] else "GLOBAL"
            out.append(f"  - [{loc}] ({e['rule']}) {e['message']}")
    if result["warnings"]:
        out.append("\n[WARNINGS — 建議人工覆核]")
        for w in result["warnings"]:
            loc = f"L{w['line']}" if w["line"] else "GLOBAL"
            out.append(f"  - [{loc}] ({w['rule']}) {w['message']}")
    return "\n".join(out)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Deterministic zh-TW De-AI text auditor."
    )
    parser.add_argument("--file", type=str, default=None, help="Input text/markdown file path (default: stdin)")
    parser.add_argument("--level", type=int, default=5, choices=range(1, 11), metavar="1-10", help="De-AI Spectrum level (default: 5)")
    parser.add_argument("--format", type=str, default="text", choices=("text", "json"), help="Output format")
    parser.add_argument("--orig-chars", type=int, default=None, help="Original text char count for shrinkage check")
    args = parser.parse_args()

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()

    result = audit_text(text, level=args.level, orig_chars=args.orig_chars)

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_report_text(result))

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
