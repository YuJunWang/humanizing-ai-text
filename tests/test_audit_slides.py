#!/usr/bin/env python3
"""Portable unit tests for skills/humanizing-slides/scripts/audit_slides.py.

Every .pptx is generated on the fly from fictional content; no real deck is stored here.

Run from repo root:
    python tests/test_audit_slides.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "humanizing-slides"
    / "scripts"
    / "audit_slides.py"
)

NS = (
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
)
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W, H = 12192000, 6858000


def _paragraphs(text: str, size: float | None) -> str:
    sz = f' sz="{int(size * 100)}"' if size else ""
    return "".join(
        f"<a:p><a:r><a:rPr{sz}/><a:t>{escape(line)}</a:t></a:r></a:p>"
        for line in text.split("\n")
    )


def box(x: float, y: float, w: float, h: float, text: str, size: float | None, ph: str = "") -> str:
    """One text box; positions are fractions of the slide. x < 0 omits the position."""
    ph_xml = f'<p:ph type="{ph}"/>' if ph else ""
    xfrm = (
        ""
        if x < 0
        else f'<a:xfrm><a:off x="{int(x * W)}" y="{int(y * H)}"/><a:ext cx="{int(w * W)}" cy="{int(h * H)}"/></a:xfrm>'
    )
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="t"/><p:cNvSpPr/><p:nvPr>{ph_xml}</p:nvPr></p:nvSpPr>'
        f"<p:spPr>{xfrm}</p:spPr><p:txBody><a:bodyPr/>{_paragraphs(text, size)}</p:txBody></p:sp>"
    )


def group(inner: str, off: tuple[float, float], scale: float) -> str:
    """A group whose children use a coordinate space scaled down by `scale`."""
    return (
        '<p:grpSp><p:nvGrpSpPr><p:cNvPr id="9" name="g"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr><a:xfrm><a:off x="{int(off[0] * W)}" y="{int(off[1] * H)}"/>'
        f'<a:ext cx="{int(W * scale)}" cy="{int(H * scale)}"/>'
        f'<a:chOff x="0" y="0"/><a:chExt cx="{W}" cy="{H}"/></a:xfrm></p:grpSpPr>{inner}</p:grpSp>'
    )


def table(rows: list[list[str]]) -> str:
    body = "".join(
        "<a:tr>"
        + "".join(f"<a:tc><a:txBody>{_paragraphs(c, 12)}</a:txBody></a:tc>" for c in row)
        + "</a:tr>"
        for row in rows
    )
    return (
        f'<p:graphicFrame><p:xfrm><a:off x="{int(0.1 * W)}" y="{int(0.4 * H)}"/>'
        f'<a:ext cx="{int(0.5 * W)}" cy="{int(0.3 * H)}"/></p:xfrm>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
        f"<a:tbl>{body}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
    )


SMARTART = (
    "<p:graphicFrame><a:graphic>"
    '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/diagram"/>'
    "</a:graphic></p:graphicFrame>"
)


def content(title: str, *extra: str) -> str:
    """A plain content slide: 28 pt title plus two cards side by side."""
    return "".join(
        (
            box(0.05, 0.10, 0.85, 0.08, title, 28),
            box(0.06, 0.35, 0.40, 0.20, "北門菜園\n48 格", 14),
            box(0.52, 0.35, 0.40, 0.20, "柳橋菜園\n36 格", 14),
        )
        + extra
    )


COVER = box(0.07, 0.30, 0.8, 0.15, "晴川市共享菜園", 44) + box(0.07, 0.50, 0.8, 0.08, "階段成果報告", 20)


def make_pptx(
    path: Path,
    slides: list[str],
    notes: dict[int, str] | None = None,
    hidden: tuple[int, ...] = (),
    file_order: list[int] | None = None,
    layout: str = "",
) -> Path:
    """Write a minimal deck. `file_order` gives the slideN.xml number used by each page."""
    notes = notes if notes is not None else {i: "備忘" for i in range(1, len(slides) + 1)}
    order = file_order or list(range(1, len(slides) + 1))

    def rels(items: list[tuple[str, str, str]]) -> str:
        return (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{g}"/>' for i, t, g in items)
            + "</Relationships>"
        )

    with zipfile.ZipFile(path, "w") as z:
        ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i}"/>' for i in range(1, len(slides) + 1))
        z.writestr(
            "ppt/presentation.xml",
            f'<p:presentation {NS}><p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="{W}" cy="{H}"/></p:presentation>',
        )
        z.writestr(
            "ppt/_rels/presentation.xml.rels",
            rels([(f"rId{i}", "slide", f"slides/slide{order[i - 1]}.xml") for i in range(1, len(slides) + 1)]),
        )
        z.writestr(
            "ppt/slideLayouts/slideLayout1.xml",
            f"<p:sldLayout {NS}><p:cSld><p:spTree>{layout}</p:spTree></p:cSld></p:sldLayout>",
        )
        for page, xml in enumerate(slides, start=1):
            n = order[page - 1]
            show = ' show="0"' if page in hidden else ""
            z.writestr(
                f"ppt/slides/slide{n}.xml",
                f"<p:sld {NS}{show}><p:cSld><p:spTree>{xml}</p:spTree></p:cSld></p:sld>",
            )
            links = [("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml")]
            if page in notes:
                links.append(("rId2", "notesSlide", f"../notesSlides/notesSlide{n}.xml"))
                z.writestr(
                    f"ppt/notesSlides/notesSlide{n}.xml",
                    f"<p:notes {NS}><p:cSld><p:spTree>"
                    + box(0, 0, 0.1, 0.1, str(page), 10, ph="sldNum")
                    + box(0, 0, 0.1, 0.1, notes[page], 12, ph="body")
                    + "</p:spTree></p:cSld></p:notes>",
                )
            z.writestr(f"ppt/slides/_rels/slide{n}.xml.rels", rels(links))
    return path


def run(*args: str) -> tuple[int, str, str]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8"
    )
    return proc.returncode, proc.stdout, proc.stderr


def audit(path: Path, *args: str) -> dict:
    rc, out, err = run("--file", str(path), "--format", "json", *args)
    assert rc == 0, f"exit {rc}: {err}"
    return json.loads(out)


def hits(result: dict, rule: str) -> list[tuple[int | None, str]]:
    return [(w["page"], w["match"]) for w in result["warnings"] if w["rule"] == rule]


# --- Tests -----------------------------------------------------------------


def test_extra_title_layers_are_listed(tmp: Path) -> None:
    """The reviewer's main edit: remove the kicker, tagline and closing line around the title."""
    page = content(
        "三處試辦",
        box(0.05, 0.05, 0.50, 0.04, "04 / 試辦成果", 11),
        box(0.85, 0.05, 0.10, 0.04, "02 / 03", 10),
        box(0.05, 0.19, 0.88, 0.05, "真正讓土地活起來的，是願意彎腰的人。", 15),
        box(0.05, 0.92, 0.88, 0.05, "三處試辦，證明這條路走得通。", 14),
    )
    d = audit(make_pptx(tmp / "layers.pptx", [COVER, page]))
    assert hits(d, "kicker") == [(2, "04 / 試辦成果")], d["warnings"]
    assert hits(d, "subtitle") == [(2, "真正讓土地活起來的，是願意彎腰的人。")], d["warnings"]
    assert hits(d, "footer_line") == [(2, "三處試辦，證明這條路走得通。")], d["warnings"]


def test_clean_page_is_quiet(tmp: Path) -> None:
    """Cards, page numbers and source notes are not extra titles; flagging them would train people to ignore the tool."""
    page = content(
        "三處試辦",
        box(0.85, 0.05, 0.10, 0.04, "2", 10),
        box(0.05, 0.90, 0.88, 0.03, "資料來源：晴川市公開統計", 12),
        box(0.05, 0.95, 0.88, 0.03, "底圖為示意", 9),
    )
    d = audit(make_pptx(tmp / "clean.pptx", [COVER, page]))
    assert d["warnings"] == [], d["warnings"]


def test_cards_directly_under_title_are_not_subtitle(tmp: Path) -> None:
    page = "".join(
        (
            box(0.05, 0.10, 0.85, 0.08, "三處試辦", 28),
            box(0.06, 0.20, 0.40, 0.05, "北門菜園的出租狀況", 16),
            box(0.52, 0.20, 0.40, 0.05, "柳橋菜園的出租狀況", 16),
        )
    )
    d = audit(make_pptx(tmp / "cards.pptx", [COVER, page]))
    assert hits(d, "subtitle") == [], d["warnings"]


def test_cover_and_divider_are_exempt(tmp: Path) -> None:
    """Covers and chapter pages legitimately carry a second line."""
    divider = (
        box(0.07, 0.19, 0.23, 0.16, "02", 60)
        + box(0.07, 0.36, 0.42, 0.12, "社區參與", 40)
        + box(0.07, 0.49, 0.42, 0.07, "Community Participation", 18)
    )
    d = audit(make_pptx(tmp / "cover.pptx", [COVER, divider]))
    assert [s["kind"] for s in d["slides"]] == ["cover", "divider"], d["slides"]
    assert d["slides"][1]["title"] == "社區參與", d["slides"]
    assert d["warnings"] == [], d["warnings"]


def test_protected_content_is_marked(tmp: Path) -> None:
    """A tagline that carries a caveat must not be deleted like an empty one."""
    page = content("效益", box(0.05, 0.19, 0.88, 0.05, "以下為推估值，依國外資料換算 18% 的增幅。", 15))
    d = audit(make_pptx(tmp / "protected.pptx", [COVER, page]))
    w = [w for w in d["warnings"] if w["rule"] == "subtitle"][0]
    assert {"推估", "國外資料", "18%"} <= set(w["protected"]), w
    assert "備忘" in w["message"], w


def test_title_shape(tmp: Path) -> None:
    slides = [
        COVER,
        content("工具對了：登記、繳費與回報都能一次完成，管理就輕了"),
        content("為什麼一定要用線上登記？"),
        content("線上登記與繳費"),
    ]
    d = audit(make_pptx(tmp / "titles.pptx", slides))
    assert [p for p, _ in hits(d, "title_length")] == [2], d["warnings"]
    assert [p for p, _ in hits(d, "title_form")] == [2], d["warnings"]  # reviewers kept plain questions


def test_same_kind_pages_with_different_names(tmp: Path) -> None:
    slides = [
        COVER,
        content("國外參考案例：青嶼市"),
        content("國外參考案例：霧港區"),
        content("參考案例"),
        content("關鍵 1：先登記"),
        content("關鍵 2：再繳費"),
    ]
    d = audit(make_pptx(tmp / "names.pptx", slides))
    found = [w for w in d["warnings"] if w["rule"] == "page_name_variants"]
    assert len(found) == 1, found
    assert found[0]["pages"] == [2, 3, 4], found


def test_page_order_hidden_and_notes(tmp: Path) -> None:
    """Page numbers must match what the user sees, not the XML file names."""
    slides = [COVER, content("甲頁"), content("乙頁")]
    d = audit(
        make_pptx(tmp / "order.pptx", slides, notes={1: "開場", 2: "  "}, hidden=(3,), file_order=[3, 1, 2])
    )
    assert [s["title"] for s in d["slides"]] == ["晴川市共享菜園", "甲頁", "乙頁"], d["slides"]
    assert [s["hidden"] for s in d["slides"]] == [False, False, True], d["slides"]
    assert [p for p, _ in hits(d, "empty_notes")] == [2, 3], d["warnings"]


def test_char_count_covers_groups_and_tables(tmp: Path) -> None:
    page = (
        box(0.05, 0.10, 0.85, 0.08, "甲頁", 28)
        + group(box(0.1, 0.5, 0.5, 0.2, "群組文字", 14), (0.1, 0.3), 0.5)
        + table([["表格", "內容"]])
        + box(0.9, 0.95, 0.05, 0.03, "2", 10)
    )
    path = make_pptx(tmp / "chars.pptx", [COVER, page])
    d = audit(path, "--max-chars", "9")
    assert d["slides"][1]["chars"] == 10, d["slides"]  # 甲頁 2 + 群組文字 4 + 表格內容 4
    assert [p for p, _ in hits(d, "slide_chars")] == [1, 2], d["warnings"]


def test_group_transform_is_applied(tmp: Path) -> None:
    """A closing line inside a scaled group still sits at the bottom of the slide."""
    page = content("三處試辦", group(box(0.0, 0.9, 1.0, 0.1, "三處試辦，證明這條路走得通。", 14), (0.1, 0.45), 0.5))
    d = audit(make_pptx(tmp / "grp.pptx", [COVER, page]))
    assert [p for p, _ in hits(d, "footer_line")] == [2], d["warnings"]


def test_placeholder_inherits_from_layout(tmp: Path) -> None:
    layout = box(0.05, 0.05, 0.9, 0.09, "按一下", 28, ph="title") + box(0.05, 0.15, 0.9, 0.06, "按一下", 16, ph="body")
    page = (
        box(-1, 0, 0, 0, "三處試辦", None, ph="title")
        + box(-1, 0, 0, 0, "真正讓土地活起來的，是願意彎腰的人。", None, ph="body")
        + box(0.06, 0.35, 0.40, 0.20, "北門菜園", 14)
    )
    d = audit(make_pptx(tmp / "layout.pptx", [COVER, page], layout=layout))
    assert d["slides"][1]["title"] == "三處試辦", d["slides"]
    assert [p for p, _ in hits(d, "subtitle")] == [2], d["warnings"]


def test_unread_content_is_reported(tmp: Path) -> None:
    """Text the script cannot see must be announced, not silently treated as clean."""
    d = audit(make_pptx(tmp / "smart.pptx", [COVER, content("流程", SMARTART)]))
    assert hits(d, "unread_content") == [(2, "SmartArt")], d["warnings"]


def test_disable_rule(tmp: Path) -> None:
    page = content("三處試辦", box(0.05, 0.05, 0.50, 0.04, "04 / 試辦成果", 11))
    path = make_pptx(tmp / "disable.pptx", [COVER, page])
    assert hits(audit(path, "--disable", "kicker"), "kicker") == []
    rc, _, err = run("--file", str(path), "--disable", "kickr")
    assert rc == 2 and "kickr" in err, (rc, err)  # a typo must not silently disable nothing
    rc, _, err = run("--file", str(path), "--disable", "lost_qualifier")
    assert rc == 2 and "lost_qualifier" in err, (rc, err)  # caveats are protected by design


def test_compare_reports_lost_caveats_and_new_numbers(tmp: Path) -> None:
    """Shortening once dropped caveats together with the filler, so before/after is checked by script."""
    before = make_pptx(
        tmp / "before.pptx",
        [COVER, content("效益", box(0.05, 0.6, 0.9, 0.05, "推估增加 18%，不含維護費", 13)), content("進度", box(0.05, 0.6, 0.9, 0.05, "經費尚未核定", 13))],
    )
    after = make_pptx(
        tmp / "after.pptx",
        [COVER, content("效益", box(0.05, 0.6, 0.9, 0.05, "增加 25%", 13)), content("進度")],
        notes={1: "備忘", 2: "不含維護費", 3: "備忘"},
    )
    d = audit(after, "--before", str(before))
    lost = {(w["page"], w["match"]) for w in d["warnings"] if w["rule"] == "lost_qualifier"}
    assert lost == {(2, "推估"), (3, "尚未")}, lost  # 不含 moved to notes, so it is not lost
    assert [m for _, m in hits(d, "new_number")] == ["25%"], d["warnings"]
    assert [m for _, m in hits(d, "lost_number")] == ["18%"], d["warnings"]


def test_compare_stays_readable(tmp: Path) -> None:
    """A removed page is one decision, not a dozen alerts; labels such as 3D or chapter 02 are not data."""
    appendix = content("附錄：灌溉系統", box(0.05, 0.6, 0.9, 0.2, "推估每日用水 90 公升\n不含雨天\n推估每月 27 度電", 13))
    chapter = content("進度", box(0.05, 0.05, 0.50, 0.04, "02 / 3D 模型", 11))
    before = make_pptx(tmp / "b.pptx", [COVER, chapter, appendix.replace("菜園", "幫浦").replace("48 格", "主機").replace("36 格", "備援")])
    after = make_pptx(tmp / "a.pptx", [COVER, content("進度")])
    d = audit(after, "--before", str(before))
    assert [p for p, _ in hits(d, "removed_page")] == [3], d["warnings"]
    w = [w for w in d["warnings"] if w["rule"] == "removed_page"][0]
    assert {"推估", "不含"} <= set(w["protected"]), w
    assert not hits(d, "lost_qualifier") and not hits(d, "lost_number"), d["warnings"]


def test_over_explained_wording_is_listed(tmp: Path) -> None:
    """AI drafts explain the deck, the label and the benefit again; list them so a person can cut them."""
    cases = {
        "簡報自我說明": "本頁先說明目前的狀況，後面幾頁再提出做法",
        "換句話再說一次": "尖峰缺車，也就是走到站點沒有車可借",
        "反駁沒人提的誤解": "這不是為了監督同仁，而是為了改善流程",
        "比喻": "調度中心就像整個系統的大腦",
        "湊排比": "補車路線更快、更準、更省力",
        "補一句好處": "系統排出補車路線，讓每一次出發都更從容",
    }
    page = content("調度", *(box(0.05, 0.6 + i * 0.03, 0.4, 0.02, t, 13) for i, t in enumerate(cases.values())))
    d = audit(make_pptx(tmp / "over.pptx", [COVER, page]))
    found = {w["kind"]: w["match"] for w in d["warnings"] if w["rule"] == "over_explained"}
    assert found == cases, found


def test_needed_explanation_is_not_flagged(tmp: Path) -> None:
    """Steps, limits and plain facts are content. Flagging them would push people to delete safety notes."""
    page = content(
        "電池更換",
        box(0.05, 0.60, 0.4, 0.02, "關閉電源後靜置 10 分鐘，再打開電池蓋", 13),
        box(0.05, 0.64, 0.4, 0.02, "電量低於 90% 退回充電站", 13),
        box(0.05, 0.68, 0.4, 0.02, "每月 52 萬元，不含維修人力", 13),
        box(0.05, 0.72, 0.4, 0.02, "讓座區共 12 席", 13),
        box(0.05, 0.76, 0.4, 0.02, "開機確認電量高於 90%，才能放回站點", 13),
    )
    d = audit(make_pptx(tmp / "needed.pptx", [COVER, page]))
    assert not hits(d, "over_explained") and not hits(d, "long_line"), d["warnings"]


def test_long_line(tmp: Path) -> None:
    long = "尖峰時段缺車的站點分布在港區與車站周邊，調度員每兩小時巡一次，遇到大型活動再加派一班人力支援"
    page = content("調度", box(0.05, 0.6, 0.4, 0.1, "港區 41 站\n" + long, 13), box(0.05, 0.92, 0.8, 0.03, "來源：" + long, 9))
    d = audit(make_pptx(tmp / "long.pptx", [COVER, page]))
    assert hits(d, "long_line") == [(2, long)], d["warnings"]


def test_next_step_label_is_protected_but_chapter_name_is_not(tmp: Path) -> None:
    """Dropping a "next step" label makes planned work read as done. A numbered chapter name claims nothing."""
    def deck(name: str, *texts: str) -> Path:
        return make_pptx(tmp / name, [COVER, content("後續工作", *(box(0.05, 0.6 + i * 0.05, 0.4, 0.03, t, 13) for i, t in enumerate(texts)))])
    after = deck("next_after.pptx", "擴大到全部分館")
    chapter = audit(after, "--before", str(deck("next_chapter.pptx", "05 / 下一步", "擴大到全部分館")))
    label = audit(after, "--before", str(deck("next_label.pptx", "下一步", "擴大到全部分館")))
    assert not hits(chapter, "lost_qualifier"), chapter["warnings"]
    assert hits(label, "lost_qualifier") == [(2, "下一步")], label["warnings"]

def test_text_report_and_bad_input(tmp: Path) -> None:
    page = content("三處試辦", box(0.05, 0.05, 0.50, 0.04, "04 / 試辦成果", 11))
    rc, out, _ = run("--file", str(make_pptx(tmp / "text.pptx", [COVER, page])))
    assert rc == 0 and "P2" in out and "04 / 試辦成果" in out and "kicker" in out, out
    bad = tmp / "bad.pptx"
    bad.write_text("not a zip", encoding="utf-8")
    rc, _, err = run("--file", str(bad))
    assert rc == 2 and err.strip(), (rc, err)


def test_input_file_is_untouched(tmp: Path) -> None:
    path = make_pptx(tmp / "ro.pptx", [COVER, content("甲頁")])
    before = path.read_bytes()
    audit(path)
    assert path.read_bytes() == before


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    assert SCRIPT.exists(), f"Missing audit script: {SCRIPT}"

    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    failures: list[str] = []
    for name, func in tests:
        with tempfile.TemporaryDirectory() as td:
            try:
                func(Path(td))
            except AssertionError as exc:
                failures.append(f"{name}: {exc}")

    if failures:
        print("FAILED TESTS:")
        for f in failures:
            print(" -", f)
        return 1
    print(f"ALL {len(tests)} SLIDE AUDIT TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
