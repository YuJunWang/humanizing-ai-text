#!/usr/bin/env python3
"""Portable unit tests for skills/humanizing-ai-text/scripts/audit_text.py.

Run from repo root:
    python tests/test_audit_text.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "humanizing-ai-text"
    / "scripts"
    / "audit_text.py"
)


def run_audit(
    tmp_dir: Path,
    text: str,
    level: int = 5,
    orig_chars: int | None = None,
    name: str = "case",
) -> tuple[int, dict]:
    fp = tmp_dir / f"{name}.md"
    fp.write_text(text, encoding="utf-8")
    cmd = [
        sys.executable,
        str(SCRIPT),
        "--file",
        str(fp),
        "--level",
        str(level),
        "--format",
        "json",
    ]
    if orig_chars is not None:
        cmd.extend(["--orig-chars", str(orig_chars)])
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    return proc.returncode, json.loads(proc.stdout)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    assert SCRIPT.exists(), f"Missing audit script: {SCRIPT}"
    failures: list[str] = []

    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)

        # T1: Dirty text + non-prose masking (frontmatter, code, URL, time, ratio)
        dirty = """---
title: 測試視頻質量
---

老實說，我們覺得這個視頻的質量還需要再觀察一下。
這不僅僅是一次更新，更是對整個系統的全面革新。
她說“這個功能,我覺得還不錯”。
他也說"這個方案可以"，我們在 15:00 開會確認。
我們在 16:9 畫面上檢查了 `視頻質量代碼` 與 `video_quality`，並把連結放到 https://example.com/視頻?a=1&b=2 。
```python
# 這裡有 視頻 質量 代碼 "測試" ，不可誤報
msg = "你好,世界"
```
"""
        rc, d = run_audit(tmp_dir, dirty, level=5, name="dirty")
        if rc != 1:
            failures.append(f"T1 expected exit code 1, got {rc}")
        err_rules = {e["rule"] for e in d["errors"]}
        for need in ("tier1_cn_terms", "ai_structural_cliches", "punctuation_errors"):
            if need not in err_rules:
                failures.append(f"T1 missing error rule: {need}")
        bad_masked = [e for e in d["errors"] if e["line"] in (2, 10, 11, 12, 13)]
        if bad_masked:
            failures.append(f"T1 false positive in masked area: {bad_masked}")
        bad_time = [e for e in d["errors"] if e["line"] == 8 and ":" in e["match"]]
        if bad_time:
            failures.append(f"T1 false positive on 15:00: {bad_time}")

        # T2: Legitimate Taiwan contextual exclusions (no false Tier 1 errors)
        tw_ok = (
            "我們目前在線上環境跑測試，並用水平儀確認垂直與水平方向。\n"
            "這個錯誤代碼是 503，原子質量與沉澱物分析也都正常。\n"
        )
        rc2, d2 = run_audit(tmp_dir, tw_ok, level=5, name="tw_ok")
        if rc2 != 0:
            failures.append(f"T2 false positive on legitimate TW terms: {d2['errors']}")

        # T3: Level 8 hard bans vs Level 5
        l8_text = (
            "這件事讓我煩了整個禮拜。\n\n"
            "**核心問題**：快取沒有清乾淨。\n\n"
            "- 重啟服務\n"
            "- 清掉舊資料\n\n"
            "我們終於修好了 🚀\n"
        )
        rc3a, d3a = run_audit(tmp_dir, l8_text, level=8, name="l8_fail")
        rc3b, d3b = run_audit(tmp_dir, l8_text, level=5, name="l5_ok")
        if rc3a != 1 or d3a["error_count"] < 4:
            failures.append(f"T3a expected L8 >= 4 errors, got {d3a['errors']}")
        if rc3b != 0:
            failures.append(f"T3b expected L5 pass, got {d3b['errors']}")

        # T4: Clean natural text (Level 8 pass)
        clean = (
            "新版匯出功能昨晚修好了，今天早上 10:00 已經部署到正式環境。\n\n"
            "之前大家每週五都要把 50 個專案一筆一筆貼到 Excel，光複製貼上就要花掉快半小時。"
            "這次改成批次下載後，勾一勾十秒內就能拿到 CSV，單次上限先壓在 500 筆，避免尖峰時段把資料庫打爆。\n"
        )
        rc4, d4 = run_audit(tmp_dir, clean, level=8, name="clean")
        if rc4 != 0:
            failures.append(f"T4 clean text failed: {d4['errors']}")

        # T5: Length shrinkage warning (exit 0)
        rc5, d5 = run_audit(tmp_dir, clean, level=5, orig_chars=1000, name="shrink")
        if rc5 != 0 or not any(
            w["rule"] == "length_shrinkage" for w in d5["warnings"]
        ):
            failures.append("T5 expected length_shrinkage warning with rc=0")

        # T6: Telegraph over-chopping warning at Level 5
        tele = "很好。真的。做完了。超棒的。沒問題。收工了。"
        _, d6 = run_audit(tmp_dir, tele, level=5, name="telegraph")
        if not any(
            w["rule"] == "burstiness" and "電報體" in w["message"]
            for w in d6["warnings"]
        ):
            failures.append("T6 expected telegraph burstiness warning")

        # T7: Low burstiness warning on monotone equal-length sentences
        monotone = (
            "我們會持續改善每個細節。我們會持續檢查每個模組。"
            "我們會持續調整每個介面。我們會持續測試每個流程。"
            "我們會持續確認每個結果。我們會持續記錄每個問題。"
        )
        _, d7 = run_audit(tmp_dir, monotone, level=5, name="monotone")
        if not any(
            w["rule"] == "burstiness" and "偏低" in w["message"]
            for w in d7["warnings"]
        ):
            failures.append("T7 expected low burstiness warning")

        # T8: Added real-world catches ('值得注意的是', '網絡', and no duplicate '數據' inside '數據庫')
        extra = "值得注意的是，網絡架構裡的數據庫還沒備份。"
        rc8, d8 = run_audit(tmp_dir, extra, level=5, name="extra")
        matches = {e["match"] for e in d8["errors"]}
        if rc8 != 1 or not {"值得注意的是", "網絡", "數據庫"}.issubset(matches):
            failures.append(f"T8 expected extra catches, got {d8['errors']}")
        if any(w["rule"] == "tier2_context_terms" and w["match"] == "數據" for w in d8["warnings"]):
            failures.append("T8 duplicated Tier 2 '數據' warning inside '數據庫'")

    if failures:
        print("FAILED TESTS:")
        for f in failures:
            print(" -", f)
        return 1

    print("ALL 8 DETERMINISTIC TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
