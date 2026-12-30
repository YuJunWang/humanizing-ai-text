#!/usr/bin/env python3
"""Read-only structural auditor for .pptx decks (zh-TW), part of humanizing-slides.

Zero external dependencies (Python 3.8+ stdlib only). It lists places worth a human look:
extra title layers, long titles, inconsistent page names, crowded pages, empty notes, and
(with --before) caveats or numbers that changed during a rewrite. It never judges whether
a sentence is meaningful, and it never modifies the deck.

Exit code:
  0 -> audit finished (everything it reports is a reminder, not a failure)
  2 -> bad arguments or unreadable file
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterator

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

RULES: dict[str, str] = {
    "kicker": "標題上方的章節小標",
    "subtitle": "標題下方的副標",
    "footer_line": "頁尾總結句",
    "title_length": "標題過長",
    "title_form": "標題是長句",
    "page_name_variants": "同類頁面的頁名不一致",
    "over_explained": "疑似多餘的解釋",
    "long_line": "單行文字過長",
    "slide_chars": "畫面字數偏多",
    "empty_notes": "講者備忘是空的",
    "unread_content": "腳本讀不到的內容",
    "removed_page": "改稿後整頁移除",
    "lost_qualifier": "改稿後消失的限定詞",
    "lost_number": "改稿後消失的數字",
    "new_number": "改稿後新出現的數字",
}

# Caveats that change what a claim means. Longer terms first so they win over substrings.
QUALIFIER_RE = re.compile(
    r"國外(?:資料|參照|案例|數據)|海外(?:資料|案例)|推估|預估|估計|估算|概估|初估|試算|模擬|假設"
    r"|暫定|規劃中|進行中|改善中|(?<!\d / )(?<!\d/)下一步|目標值|業者自述|自述"
    r"|不含|未含|不包含|不計|未計入|扣除"
    r"|尚未|尚待|仍待|待(?:檢核|細檢|確認|查證|核對|核定|驗證|補|定)"
    r"|示意|僅供|約(?=\s*\d)|至少|最多|上限|下限|視[^，。；\n]{1,12}?(?:而定|決定)"
)
# Skips labels such as 3D and AC-131, and zero-padded chapter numbers such as 02.
NUMBER_RE = re.compile(r"(?<![A-Za-z\d.,-])(?!0\d)\d[\d,]*(?:\.\d+)?(?![\dD])(?:\s?[%％‰])?")
PAGE_NO_RE = re.compile(r"^(?:P\.?|第)?\s*\d+\s*(?:頁)?(?:\s*[/／|]\s*\d+)?$", re.IGNORECASE)
SOURCE_RE = re.compile(
    r"^[（(＊*※\s]*(?:資料來源|圖片來源|來源|出處|註|備註|附註|底圖|圖說|圖[:：]|Source|Note)|示意圖",
    re.IGNORECASE,
)
# Wording that often explains what the page already shows. A hit is a question, not a verdict.
OVER_EXPLAINED: list[tuple[str, re.Pattern[str]]] = [
    ("簡報自我說明", re.compile(r"本頁|本簡報|後面幾頁|上一頁|下一頁|以下(?:依|將|列出|說明)|如下所示|另有[^，。\n]{1,8}(?:附錄|附件|收錄)|(?:收錄|彙整)於")),
    ("換句話再說一次", re.compile(r"也就是|換句話說|簡單來說|簡單說|意思是|等於是說")),
    ("反駁沒人提的誤解", re.compile(r"不是[^。\n]{1,24}?而是|不只是?|不僅")),
    ("比喻", re.compile(r"就像|如同|彷彿|是[^，。；\n]{0,10}(?:大腦|心臟|靈魂|基石|橋樑|引擎|鑰匙|雙手)")),
    ("湊排比", re.compile(r"更[^、，。\n]{1,5}、更[^、，。\n]{1,5}")),
    ("補一句好處", re.compile(r"[，,；](?:讓|使|進而|從而|藉此|就能|就不會)[^，。；\n]{3,}")),
]
SKIP_PLACEHOLDERS = {"sldNum", "ftr", "dt", "hdr"}
TITLE_PLACEHOLDERS = {"title", "ctrTitle"}


@dataclass
class Box:
    text: str
    size: float | None
    x: float | None = None
    y: float | None = None
    w: float = 0.0
    h: float = 0.0
    ph: str | None = None

    @property
    def placed(self) -> bool:
        return self.y is not None

    @property
    def bottom(self) -> float:
        return (self.y or 0.0) + self.h


@dataclass
class Slide:
    page: int
    hidden: bool
    boxes: list[Box] = field(default_factory=list)
    table_text: list[str] = field(default_factory=list)
    notes: str = ""
    unread: list[str] = field(default_factory=list)
    title: Box | None = None
    kind: str = "content"

    @property
    def screen_text(self) -> str:
        return "\n".join([b.text for b in self.boxes] + self.table_text)

    @property
    def chars(self) -> int:
        return len(re.sub(r"\s+", "", self.screen_text))


# --- Reading the file --------------------------------------------------------


def _rels(z: zipfile.ZipFile, part: str) -> dict[str, tuple[str, str]]:
    name = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if name not in z.namelist():
        return {}
    out: dict[str, tuple[str, str]] = {}
    for rel in ET.fromstring(z.read(name)):
        if rel.get("TargetMode") == "External":
            continue
        target = rel.get("Target", "")
        path = target.lstrip("/") if target.startswith("/") else posixpath.join(posixpath.dirname(part), target)
        out[rel.get("Id", "")] = (rel.get("Type", "").rsplit("/", 1)[-1], posixpath.normpath(path))
    return out


def _related(z: zipfile.ZipFile, part: str, kind: str) -> tuple[str, ET.Element] | None:
    for rel_type, target in _rels(z, part).values():
        if rel_type == kind and target in z.namelist():
            return target, ET.fromstring(z.read(target))
    return None


def _body_text(body: ET.Element) -> str:
    lines = []
    for para in body.iter(A + "p"):
        parts = []
        for node in para:
            if node.tag == A + "br":
                parts.append("\n")
            elif node.tag == A + "r" or (node.tag == A + "fld" and node.get("type") != "slidenum"):
                parts.append(node.findtext(A + "t") or "")
        lines.append("".join(parts))
    return "\n".join(line for line in lines if line.strip()).strip()


def _xfrm(el: ET.Element) -> ET.Element | None:
    for path in (f"{P}spPr/{A}xfrm", f"{P}grpSpPr/{A}xfrm", f"{P}xfrm"):
        found = el.find(path)
        if found is not None and found.find(A + "off") is not None:
            return found
    return None


def _placeholder(sp: ET.Element) -> ET.Element | None:
    return sp.find(f"{P}nvSpPr/{P}nvPr/{P}ph")


def _find_placeholder(root: ET.Element | None, ph: ET.Element, by_idx: bool) -> ET.Element | None:
    if root is None:
        return None
    aliases = {"ctrTitle": "title", "subTitle": "body"}
    kind = ph.get("type", "body")
    kind = kind if by_idx else aliases.get(kind, kind)
    fallback = None
    for sp in root.iter(P + "sp"):
        other = _placeholder(sp)
        if other is None:
            continue
        if by_idx and ph.get("idx") and other.get("idx") == ph.get("idx"):
            return sp
        if fallback is None and other.get("type", "body") == kind:
            fallback = sp
    return fallback


def _list_style_size(el: ET.Element | None) -> float | None:
    if el is None:
        return None
    node = el.find(f".//{A}lvl1pPr/{A}defRPr")
    return int(node.get("sz")) / 100 if node is not None and node.get("sz") else None


def _font_size(sp: ET.Element, parents: list[ET.Element | None], ph: ET.Element | None, master: ET.Element | None) -> float | None:
    """Size of the largest run, falling back through list styles, layout and master."""
    body = sp.find(P + "txBody")
    if body is None:
        return None
    sizes = [
        int(rpr.get("sz")) / 100
        for run in body.iter(A + "r")
        for rpr in run.findall(A + "rPr")
        if rpr.get("sz") and (run.findtext(A + "t") or "").strip()
    ]
    size = max(sizes) if sizes else None
    if size is None:
        for source in [sp, *parents]:
            size = _list_style_size(source.find(f"{P}txBody/{A}lstStyle") if source is not None else None)
            if size is not None:
                break
    if size is None and ph is not None and master is not None:
        style = "titleStyle" if ph.get("type") in TITLE_PLACEHOLDERS else "bodyStyle"
        size = _list_style_size(master.find(f"{P}txStyles/{P}{style}"))
    fit = body.find(f"{A}bodyPr/{A}normAutofit")
    if size is not None and fit is not None and fit.get("fontScale", "").isdigit():
        size *= int(fit.get("fontScale")) / 100000
    return size


Transform = tuple  # (scale_x, offset_x, scale_y, offset_y) in EMU


def _walk(tree: ET.Element, t: Transform = (1.0, 0.0, 1.0, 0.0)) -> Iterator[tuple[ET.Element, Transform]]:
    """Yield drawable elements with the transform of their enclosing groups."""
    for el in tree:
        if el.tag == MC + "AlternateContent":
            choice = el.find(MC + "Choice")  # Fallback repeats the same content
            if choice is not None:
                yield from _walk(choice, t)
        elif el.tag == P + "grpSp":
            x = _xfrm(el)
            inner = t
            if x is not None and x.find(A + "chOff") is not None and x.find(A + "chExt") is not None:
                off, ext, ch_off, ch_ext = (x.find(A + n) for n in ("off", "ext", "chOff", "chExt"))
                sx = int(ext.get("cx")) / (int(ch_ext.get("cx")) or 1)
                sy = int(ext.get("cy")) / (int(ch_ext.get("cy")) or 1)
                ox = int(off.get("x")) - int(ch_off.get("x")) * sx
                oy = int(off.get("y")) - int(ch_off.get("y")) * sy
                inner = (t[0] * sx, t[0] * ox + t[1], t[2] * sy, t[2] * oy + t[3])
            yield from _walk(el, inner)
        elif el.tag in (P + "sp", P + "graphicFrame"):
            yield el, t


def _read_slide(z: zipfile.ZipFile, part: str, page: int, width: int, height: int) -> Slide:
    root = ET.fromstring(z.read(part))
    slide = Slide(page=page, hidden=root.get("show") in ("0", "false"))
    layout = _related(z, part, "slideLayout")
    master = _related(z, layout[0], "slideMaster") if layout else None
    layout_root = layout[1] if layout else None
    master_root = master[1] if master else None

    tree = root.find(f"{P}cSld/{P}spTree")
    for el, t in _walk(tree) if tree is not None else ():
        if el.tag == P + "graphicFrame":
            data = el.find(f"{A}graphic/{A}graphicData")
            uri = data.get("uri", "") if data is not None else ""
            if uri.endswith("/table"):
                slide.table_text += [x for x in (_body_text(c) for c in el.iter(A + "tc")) if x]
            else:
                slide.unread.append(
                    "SmartArt" if uri.endswith("/diagram") else "圖表" if "chart" in uri else "嵌入物件"
                )
            continue
        ph = _placeholder(el)
        if ph is not None and ph.get("type") in SKIP_PLACEHOLDERS:
            continue
        body = el.find(P + "txBody")
        text = _body_text(body) if body is not None else ""
        if not text or PAGE_NO_RE.match(text) and ("/" in text or "／" in text):
            continue
        parents = [_find_placeholder(layout_root, ph, True), _find_placeholder(master_root, ph, False)] if ph is not None else []
        box = Box(text, _font_size(el, parents, ph, master_root), ph=ph.get("type", "body") if ph is not None else None)
        own = _xfrm(el)
        x = own if own is not None else next((f for f in (_xfrm(p) for p in parents if p is not None) if f is not None), None)
        if x is not None:
            off, ext = x.find(A + "off"), x.find(A + "ext")
            box.x = (int(off.get("x")) * t[0] + t[1]) / width
            box.y = (int(off.get("y")) * t[2] + t[3]) / height
            box.w = int(ext.get("cx")) * t[0] / width
            box.h = int(ext.get("cy")) * t[2] / height
        # A bare number in a corner is the page number, not content.
        if PAGE_NO_RE.match(text) and box.placed and (box.y > 0.88 or (box.y < 0.12 and box.x > 0.75)):
            continue
        slide.boxes.append(box)

    notes = _related(z, part, "notesSlide")
    if notes:
        slide.notes = "\n".join(
            _body_text(sp.find(P + "txBody"))
            for sp in notes[1].iter(P + "sp")
            if sp.find(P + "txBody") is not None
            and (_placeholder(sp) is None or _placeholder(sp).get("type", "body") not in SKIP_PLACEHOLDERS)
        ).strip()
    _classify(slide)
    return slide


def _classify(slide: Slide) -> None:
    named = [b for b in slide.boxes if b.ph in TITLE_PLACEHOLDERS]
    if named:
        slide.title = named[0]
    else:
        # No title placeholder: the largest wording in the upper part of the page.
        words = [
            b for b in slide.boxes
            if b.placed and b.size and b.y < 0.4 and re.search(r"[\u4e00-\u9fff]|[A-Za-z]{3,}", b.text)
        ]
        if words:
            top = max(b.size for b in words)
            slide.title = min((b for b in words if b.size == top), key=lambda b: b.y)
    if slide.page == 1:
        slide.kind = "cover"
    elif slide.title and (slide.title.size or 0) >= 36 and len(slide.boxes) <= 6 and not slide.table_text:
        slide.kind = "divider"


def read_deck(path: str) -> list[Slide]:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("ppt/presentation.xml"))
        size = root.find(P + "sldSz")
        width, height = (int(size.get("cx")), int(size.get("cy"))) if size is not None else (12192000, 6858000)
        rels = _rels(z, "ppt/presentation.xml")
        return [
            _read_slide(z, rels[s.get(R + "id")][1], page, width, height)
            for page, s in enumerate(root.iter(P + "sldId"), start=1)
        ]


# --- Checks --------------------------------------------------------------------


def _one_line(text: str) -> str:
    return re.sub(r"\s*\n\s*", " ", text).strip()


def _protected(text: str) -> list[str]:
    found = [m.group(0) for m in QUALIFIER_RE.finditer(text)]
    found += [m.group(0).strip() for m in NUMBER_RE.finditer(text)]
    return list(dict.fromkeys(found))


def _warning(rule: str, page: int | None, match: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"rule": rule, "page": page, "match": match, "message": message, **extra}


def _alone_in_row(box: Box, boxes: list[Box]) -> bool:
    for other in boxes:
        if other is box or not other.placed:
            continue
        overlap = min(box.bottom, other.bottom) - max(box.y, other.y)
        if overlap > 0.5 * min(box.h, other.h):
            return False
    return True


def _title_layers(slide: Slide) -> list[dict[str, Any]]:
    """Find the kicker, subtitle and closing line by position and size relative to the title."""
    title = slide.title
    if title is None or not title.placed or slide.kind != "content":
        return []
    others = [b for b in slide.boxes if b is not title and b.placed]
    smaller = [b for b in others if b.size is None or title.size is None or b.size <= title.size * 0.75]
    found: list[tuple[str, Box]] = []

    for b in smaller:
        chars = len(re.sub(r"\s+", "", b.text))
        if b.y < title.y and b.bottom <= title.y + 0.3 * title.h and chars <= 24 and b.x < title.x + 0.5 * title.w:
            found.append(("kicker", b))
        elif (
            title.y + 0.5 * title.h <= b.y <= title.bottom + 0.06
            and b.h <= 0.12 and b.w >= 0.35 and chars <= 80
            and _alone_in_row(b, others)
        ):
            found.append(("subtitle", b))

    low = [
        b for b in smaller
        if b.y >= 0.8 and b.w >= 0.35 and (b.size is None or b.size >= 12)
        and not SOURCE_RE.search(b.text) and _alone_in_row(b, others)
    ]
    if low:
        found.append(("footer_line", max(low, key=lambda b: b.y)))

    out = []
    for rule, b in found:
        text = _one_line(b.text)
        keep = _protected(text)
        hint = f"；內含 {'、'.join(keep)}，要刪就先移到小字或備忘" if keep and rule != "kicker" else ""
        out.append(_warning(rule, slide.page, text, f"疑似{RULES[rule]}：「{text}」{hint}", protected=keep))
    return out


def _width(text: str) -> float:
    """Full-width characters count 1, half-width characters count 0.5."""
    return sum(0.5 if ord(c) < 0x2E80 else 1.0 for c in re.sub(r"\s+", " ", text).strip())


def _title_shape(slide: Slide, max_title: float) -> list[dict[str, Any]]:
    if slide.title is None or slide.kind != "content":
        return []
    text = _one_line(slide.title.text)
    out = []
    width = _width(text)
    if width > max_title:
        out.append(_warning("title_length", slide.page, text, f"標題約 {width:g} 字，超過 {max_title:g} 字：「{text}」"))
    colons, commas = len(re.findall(r"[:：]", text)), len(re.findall(r"[,，]", text))
    reason = (
        "冒號後面又接逗號長句" if colons and commas
        else "有兩個以上冒號" if colons > 1
        else "是完整句子" if re.search(r"[。！!]$", text)
        else ""
    )
    if reason:
        out.append(_warning("title_form", slide.page, text, f"標題{reason}，考慮改成名詞短語：「{text}」"))
    return out


def _wordy_lines(slide: Slide, max_line: float) -> list[dict[str, Any]]:
    if slide.kind != "content":
        return []
    out = []
    for box in slide.boxes:
        if box is slide.title or SOURCE_RE.search(box.text):
            continue
        for line in (part.strip() for part in box.text.split("\n")):
            kinds = [kind for kind, pattern in OVER_EXPLAINED if pattern.search(line)]
            if kinds:
                kind = "、".join(kinds)
                keep = _protected(line)
                hint = f"；內含 {'、'.join(keep)}，刪改時要留著" if keep else ""
                out.append(_warning("over_explained", slide.page, line, f"{kind}：「{line}」{hint}", kind=kind, protected=keep))
            width = _width(line)
            if width > max_line:
                out.append(_warning("long_line", slide.page, line, f"單行約 {width:g} 字，超過 {max_line:g} 字：「{line}」"))
    return out


def _page_names(slides: list[Slide]) -> list[dict[str, Any]]:
    """Pages of the same kind should share one name, e.g. every case page is 「參考案例」."""
    names: dict[str, list[Slide]] = {}
    for s in slides:
        if s.title is None or s.kind != "content":
            continue
        name = re.split(r"[:：]", _one_line(s.title.text), maxsplit=1)[0].strip()
        if len(name) >= 3 and not re.search(r"\d$", name):  # 「關鍵 1」「關鍵 2」 is a deliberate series
            names.setdefault(name, []).append(s)

    out = []
    used: set[str] = set()
    for core in sorted(names, key=len):
        if core in used:
            continue
        family = [n for n in names if core in n and n not in used]
        members = sorted((s for n in family for s in names[n]), key=lambda s: s.page)
        titles = list(dict.fromkeys(_one_line(s.title.text) for s in members))
        if len(members) < 2 or len(titles) < 2:
            continue
        used.update(family)
        pages = [s.page for s in members]
        out.append(
            _warning(
                "page_name_variants", pages[0], core,
                f"第 {'、'.join(map(str, pages))} 頁看起來是同類頁面，頁名卻不同：{'／'.join(titles)}",
                pages=pages,
            )
        )
    return out


def audit_deck(slides: list[Slide], max_chars: int = 400, max_title: float = 20, max_line: float = 40) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for s in slides:
        out += _title_layers(s)
        out += _title_shape(s, max_title)
        out += _wordy_lines(s, max_line)
        if s.chars > max_chars:
            out.append(_warning("slide_chars", s.page, f"{s.chars} 字", f"畫面文字 {s.chars} 字，超過 {max_chars} 字"))
        if not s.notes:
            out.append(_warning("empty_notes", s.page, "", "講者備忘是空的"))
        for kind, n in Counter(s.unread).items():
            out.append(_warning("unread_content", s.page, kind, f"有 {n} 個{kind}，裡面的文字沒有檢查，請人工看"))
    return out + _page_names(slides)


# --- Before / after ----------------------------------------------------------------


def _all_text(slide: Slide) -> str:
    return slide.screen_text + "\n" + slide.notes


def _bigrams(text: str) -> set[str]:
    t = re.sub(r"\s+", "", text)
    return {t[i : i + 2] for i in range(len(t) - 1)}


def _pair_pages(before: list[Slide], after: list[Slide]) -> dict[int, Slide]:
    """Pair each original page with at most one rewritten page, best wording match first.

    One-to-one matters: pages built from the same template would otherwise all match one survivor,
    and a removed page would show up as dozens of lost caveats instead of one removed page.
    """
    old = [(s, _bigrams(s.screen_text)) for s in before]
    new = [(s, _bigrams(s.screen_text)) for s in after]
    scored = sorted(
        (
            (2 * len(b & a) / max(1, len(b) + len(a)) - abs(s.page - t.page) * 0.001, s.page, t)
            for s, b in old
            for t, a in new
        ),
        key=lambda item: -item[0],
    )
    pairs: dict[int, Slide] = {}
    taken: set[int] = set()
    for score, page, target in scored:
        if score >= 0.2 and page not in pairs and target.page not in taken:
            pairs[page] = target
            taken.add(target.page)
    return pairs

def _numbers(slides: list[Slide]) -> dict[str, int]:
    """Every distinct number with the first page it appears on."""
    out: dict[str, int] = {}
    for s in slides:
        for m in NUMBER_RE.finditer(_all_text(s)):
            out.setdefault(re.sub(r"[\s,]", "", m.group(0)).replace("％", "%"), s.page)
    return out


def compare_decks(before: list[Slide], after: list[Slide]) -> list[dict[str, Any]]:
    out = []
    remaining = []
    pairs = _pair_pages(before, after)
    for s in before:
        match = pairs.get(s.page)
        if match is None:
            title = _one_line(s.title.text) if s.title else ""
            keep = _protected(_all_text(s))
            hint = f"；內含 {'、'.join(keep[:8])}{'…' if len(keep) > 8 else ''}" if keep else ""
            out.append(_warning("removed_page", s.page, title, f"原稿第 {s.page} 頁「{title}」，改後找不到對應的頁面，可能刪除或併入別頁{hint}", protected=keep))
            continue
        remaining.append(s)
        seen = {m.group(0) for m in QUALIFIER_RE.finditer(_all_text(match))}
        for line in _all_text(s).split("\n"):
            for m in QUALIFIER_RE.finditer(line):
                term = m.group(0)
                if term not in seen:
                    seen.add(term)
                    out.append(
                        _warning("lost_qualifier", s.page, term, f"原稿「{line.strip()}」的「{term}」，改後第 {match.page} 頁的畫面與備忘都找不到")
                    )
    old, new = _numbers(remaining), _numbers(after)
    everything = _numbers(before)
    out += [_warning("lost_number", p, n, f"原稿第 {p} 頁的 {n}，改後整份都找不到") for n, p in old.items() if n not in new]
    out += [_warning("new_number", p, n, f"改後第 {p} 頁的 {n}，原稿沒有，請確認來源") for n, p in new.items() if n not in everything]
    return out


# --- Output --------------------------------------------------------------------------


def build_result(path: str, slides: list[Slide], warnings: list[dict[str, Any]], disabled: list[str]) -> dict[str, Any]:
    warnings = [w for w in warnings if w["rule"] not in disabled]
    warnings.sort(key=lambda w: (w["page"] or 0, list(RULES).index(w["rule"])))
    return {
        "file": path,
        "slide_count": len(slides),
        "total_chars": sum(s.chars for s in slides),
        "warning_count": len(warnings),
        "by_rule": dict(Counter(w["rule"] for w in warnings)),
        "disabled": disabled,
        "slides": [
            {
                "page": s.page,
                "kind": s.kind,
                "hidden": s.hidden,
                "title": _one_line(s.title.text) if s.title else None,
                "chars": s.chars,
                "has_notes": bool(s.notes),
            }
            for s in slides
        ],
        "warnings": warnings,
    }


def format_report_text(result: dict[str, Any]) -> str:
    out = [
        "=== humanizing-slides Audit（全部是提醒，由人決定要不要改）===",
        f"Slides: {result['slide_count']} | Chars: {result['total_chars']} | Warnings: {result['warning_count']}",
    ]
    if result["by_rule"]:
        out.append("  ".join(f"{r}={n}" for r, n in result["by_rule"].items()))
    if result["disabled"]:
        out.append(f"Disabled: {', '.join(result['disabled'])}")
    by_page: dict[int, list[dict[str, Any]]] = {}
    for w in result["warnings"]:
        by_page.setdefault(w["page"], []).append(w)
    for page, items in by_page.items():
        out.append(f"\n[P{page}]")
        out += [f"  - ({w['rule']}) {w['message']}" for w in items]
    return "\n".join(out)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Read-only structural auditor for .pptx decks (zh-TW).",
        epilog="Rules: " + ", ".join(RULES),
    )
    parser.add_argument("--file", required=True, help="Input .pptx")
    parser.add_argument("--before", help="Original .pptx; also report caveats and numbers that changed")
    parser.add_argument("--format", default="text", choices=("text", "json"), help="Output format")
    parser.add_argument("--disable", default="", help="Comma-separated rule names to turn off")
    parser.add_argument("--max-chars", type=int, default=400, help="On-screen characters per slide (default: 400)")
    parser.add_argument("--max-title", type=float, default=20, help="Title length in full-width characters (default: 20)")
    parser.add_argument("--max-line", type=float, default=40, help="Length of one line of body text in full-width characters (default: 40)")
    args = parser.parse_args()

    disabled = [r.strip() for r in args.disable.split(",") if r.strip()]
    unknown = [r for r in disabled if r not in RULES]
    if unknown:
        parser.error(f"unknown rule: {', '.join(unknown)} (choose from {', '.join(RULES)})")

    if "lost_qualifier" in disabled:
        parser.error("lost_qualifier cannot be disabled: a dropped caveat changes what the slide claims")

    try:
        slides = read_deck(args.file)
        warnings = audit_deck(slides, args.max_chars, args.max_title, args.max_line)
        if args.before:
            warnings += compare_decks(read_deck(args.before), slides)
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        print(f"讀不到簡報：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    result = build_result(args.file, slides, warnings, disabled)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.format == "json" else format_report_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
