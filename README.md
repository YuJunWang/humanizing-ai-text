# Humanizing AI Text

專為繁體中文設計的去 AI 八股味與動態語氣調控工具。拒絕機械式的對稱排比，告別空洞的學術虛詞，並內建零依賴確定性稽核腳本。

[![Version: 2.1.0](https://img.shields.io/badge/Version-2.1.0-0EA5E9.svg)](#v21-新增簡報去-ai-化)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Lang: zh-TW](https://img.shields.io/badge/Language-繁體中文-orange.svg)](https://github.com/YuJunWang/humanizing-ai-text)
[![De-AI Spectrum](https://img.shields.io/badge/Spectrum-1--10-7928CA.svg)](#去-ai-化光譜-the-de-ai-spectrum)
[![ADHD Friendly](https://img.shields.io/badge/ADHD-Friendly-FF4081.svg)](#去-ai-化光譜-the-de-ai-spectrum)
[![Antigravity](https://img.shields.io/badge/Antigravity-Ready-2E7D32.svg)](https://github.com/YuJunWang/humanizing-ai-text)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Compatible-D97706.svg)](https://github.com/YuJunWang/humanizing-ai-text)
[![Cursor Rules](https://img.shields.io/badge/Cursor-.cursorrules-007ACC.svg)](prompts/system-prompt.md)
[![ChatGPT / Claude Web](https://img.shields.io/badge/ChatGPT%20%7C%20Claude-Web%20Ready-10A37F.svg)](prompts/quick-instruction.md)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/YuJunWang/humanizing-ai-text/pulls)

---

## 為什麼做這個？

現在用大型語言模型寫草稿很方便，但生成出來的文字往往充滿一股濃厚的「AI 味」。

滿篇的「在此背景下」、「深入探討」，隨處可見「不僅僅是……更是……」的對稱句型（完整分類見 [docs/24-ai-cliches.md](docs/24-ai-cliches.md)）。這類文字看似客氣完整，實際讀起來卻非常疲勞。

過去常見的解法，多半只是在提示詞裡加上「請像人類一樣自然對話」，結果模型反而開始瘋狂在開頭塞「老實說」、「坦白講」。這種刻意的偽裝，讀起來更尷尬。

這套工具的核心順序很單純：**先保住事實 → 再清掉 AI 味與敘事套路 → 最後才依情境調節語氣。**

---

## v2.1 新增：簡報去 AI 化

文章和簡報的問題不一樣。文章多半是用詞和語氣；簡報多半是疊層和過度解釋：同一頁疊了章節小標、標題、副標和總結句，條列裡又補名詞解釋、好處、比喻和評語。

所以 v2.1 新增並列的 skill `humanizing-slides`，原有的 `humanizing-ai-text` 不變：

| 要處理的文字 | 用哪一個 |
| :--- | :--- |
| 簡報畫面上的字、簡報大綱 | `humanizing-slides` |
| 講者備忘、文章、信件、README | `humanizing-ai-text` |

- **規則有出處，也可以關掉**：整理自一家事務所的審稿習慣，不是所有簡報的通則。用 `--disable` 可以關掉個別規則。
- **一條一個事實**：每半句都問「拿掉後，聽眾會少知道什麼」。不會少的，移到備忘或刪掉；操作步驟和安全規定逐步保留。
- **限定條件優先於精簡**：「推估」「不含某項」「尚未核定」這類字，改完一定要找得到。腳本會比對改稿前後，列出消失的限定詞與新出現的數字。
- **只提醒，不判失敗**：腳本依位置和字級推測副標、總結句，會有誤判，最後由人決定。

---

## v2.0 升級重點

| 升級面向 | 做了什麼改動 |
| :--- | :--- |
| **輕量主控台 + 單層參考庫** | 把原本 54 行純口號規範拆成精簡 `SKILL.md` 與 3 份單層 `references/`（皆含頂部 `Content List`），按需載入不浪費 Token。 |
| **零依賴確定性稽核腳本** | 新增 `skills/humanizing-ai-text/scripts/audit_text.py`（純 Python 3.8+ 標準庫），自動攔截中國用語、AI 八股句型、標點引號錯誤、L8–10 硬禁令違規，並計算句長變化（Burstiness CV / Fano Factor）與長文防縮水指標。 |
| **敘事架構解構（StoryScope 2026）** | 不再只洗字詞，補齊打破單線性安全收束、道德說教閉環與 RLHF 兩面討好結論的結構反制規則。 |
| **兩岸詞彙分級表** | 區分 **Tier 1 必換中國用語（60+ 組）** 與 **Tier 2 語境判斷詞**（例如工程語境的「效能優化」、「數據分析」不誤殺）。 |
| **智慧分流與護稿模式** | 短文且文體明確時自動套用預設刻度快速出稿；長文（> 800 字）自動啟動兩輪診斷護稿，並以 `[請補充：...]` 標示缺漏佐證，絕不擅自捏造。 |

---

## 去 AI 化光譜 (The De-AI Spectrum)

日常工作對文字的要求完全不同。寫給工程師的待辦清單，不需要任何多餘情緒；寫給團隊的檢討紀錄，如果全是冰冷的條列，又顯得缺乏共鳴。

你可以隨時指定光譜數值 `[Spectrum: 1-10]` 來調校輸出風格：

| 光譜級別 | 風格定位 | 核心特徵 | 適合情境 |
| :--- | :--- | :--- | :--- |
| **Level 1-3** | ⚡ **效率派**<br>*(High-Efficiency / ADHD-Friendly)* | 完整 ADHD 5 規則：行動開頭、單一編號步驟、2 分鐘起手小步結尾、抑制岔題、重申進度與精確時間 | PR 說明、SOP、Bug 修復紀錄、緊急任務交辦 |
| **Level 4-7** | ⚖️ **平衡派**<br>*(The Balanced Professional)* | 1–2 句脈絡或結論，複雜資訊清楚條列，語氣溫潤自然 | 跨部門信件、產品更新通知、進度報告 |
| **Level 8-10** | 🎭 **情感派**<br>*(High-Authenticity / Human Noise)* | **硬禁令**：嚴禁粗體、垂直清單與 Emoji；回歸純段落，允許主觀斷言與具體動作細節 | 個人技術心得、團隊檢討、社群隨筆、致歉信 |

---

## 實戰示範：同一起資料庫事故的三種寫法

這是一段開發情境的文字對比（完整背景與點評請參閱 [examples/database-incident.md](examples/database-incident.md)）。

**原始事件事實（所有數字與時間皆源自這裡，絕不捏造）：**
今天（週五）12:00 促銷上線，Redis 快取被打穿導致 PostgreSQL CPU 飆至 98%、首頁延遲從 0.3 秒升至 3.4 秒；後端已於 12:30 補上查詢互斥鎖並將原本統一 10 分鐘的快取過期時間打散為 8–12 分鐘（延遲降回 0.3 秒），尚待前端於 15:00 前確認 Sentry 錯誤率歸零，團隊下午補跑壓測因應明日高峰。

### ❌ 原始 AI 生成內容 (典型的 AI 八股體)
> 在這個瞬息萬變的數位時代，系統的穩定性不僅僅是技術指標，更是企業維持競爭力至關重要的一環。本次首頁延遲問題的優化過程中，我們致力於賦能架構彈性，透過深入探討快取機制與資料庫查詢效能，提供無縫且強大的操作體驗。總結來說，面對未來的挑戰與展望，我們將持續監控各項指標，以確保服務質量。

### ⚡ Level 2 效率派改寫 (符合 ADHD 5 規則)
> 請前端團隊在今天（週五）15:00 前，完成首頁修復後的驗收並回報結果（目前進度：後端已於 12:30 修復完成）。
>
> 1. 開啟 Sentry 首頁錯誤面板，確認 12:30 後的逾時錯誤率是否歸零。
> 2. 重新載入正式環境首頁，確認回應時間維持在 0.3 秒左右。
> 3. 在事故群組回報驗收結果（異常直接貼錯誤截圖與連結）。
>
> 背景（供留存）：12:00 促銷流量打穿 Redis 快取，導致 PostgreSQL CPU 飆到 98%、首頁延遲升至 3.4 秒；已補上查詢互斥鎖並將快取過期時間打散為 8–12 分鐘，延遲已降回 0.3 秒。
>
> 你現在的第一步：點開 Sentry 首頁錯誤面板，確認 12:30 後沒有新的逾時紀錄。

### ⚖️ Level 5 平衡派改寫 (專業自然，結構清楚)
> 今天中午 12:00 促銷上線時，首頁載入一度卡到 3.4 秒。緊急排查後確認是 Redis 快取被打穿，幾萬筆請求同時衝進 PostgreSQL，資料庫 CPU 直接飆到 98%。
>
> 我們在 12:30 前完成修復，目前進度如下：
> - 補上了查詢互斥鎖，並把快取過期時間從統一 10 分鐘打散成 8–12 分鐘。
> - 首頁回應時間已降回原本的 0.3 秒，伺服器負載恢復平穩。
> - 今天下午 15:00 前要請前端協助確認 Sentry 錯誤率歸零，團隊下午會完成壓測，避免明天流量高峰再炸一次。

### 🎭 Level 8 情感派改寫 (零粗體、零清單、零 Emoji)
> 今天中午 12:00 促銷一開，首頁差點整組報銷。
>
> 幾萬筆查詢瞬間把 Redis 快取衝垮，全數灌進 PostgreSQL，資料庫 CPU 直接飆到 98%，首頁卡到 3.4 秒。還好 12:30 前趕緊補上漏掉的查詢互斥鎖，順手把統一 10 分鐘的快取過期時間打散到 8–12 分鐘，回應時間總算壓回原本的 0.3 秒。
>
> 現在就等前端下午三點前看一眼 Sentry 確認錯誤歸零，我們下午還要補跑壓測，畢竟明天還有一波高峰。今晚先別高興太早，等壓測穩了再準時下班。

---

## 確定性稽核腳本與測試

不需要安裝任何第三方套件，只要有 Python 3.8+ 就能跑：

```bash
# 稽核草稿（level 1-10；Error 會回傳 Exit Code 1）
python skills/humanizing-ai-text/scripts/audit_text.py --file draft.md --level 5

# 長文防縮水檢查 + JSON 輸出
python skills/humanizing-ai-text/scripts/audit_text.py --file draft.md --level 8 --orig-chars 1200 --format json

# 檢查簡報結構（只讀不改）
python skills/humanizing-slides/scripts/audit_slides.py --file deck.pptx

# 比對改稿前後，列出消失的限定詞與數字
python skills/humanizing-slides/scripts/audit_slides.py --file after.pptx --before before.pptx

# 執行單元測試
python tests/test_audit_text.py
python tests/test_audit_slides.py
```

`audit_text.py` 會先遮罩 YAML frontmatter、程式碼區塊、行內 code 與 URL，避免技術文件誤報。

---

## 目錄結構

```text
humanizing-ai-text/
├── plugin.json
├── SKILL.md                                     # 根目錄入口（Claude Code 等工具可直接讀取）
├── README.md
├── LICENSE
├── skills/humanizing-ai-text/
│   ├── SKILL.md                                 # 精簡主控台
│   ├── references/
│   │   ├── ai-traces-zh-tw.md                   # 24 種 AI 痕跡、翻譯腔、英文指紋與 StoryScope 結構解構
│   │   ├── taiwan-localization.md               # Tier 1/2 兩岸詞彙分級表與標點空白規範
│   │   └── spectrum-profiles.md                 # 光譜 1-10、ADHD 5 規則、三階對照與反過頭紅線
│   └── scripts/
│       └── audit_text.py                        # 零依賴確定性稽核腳本
├── skills/humanizing-slides/
│   ├── SKILL.md                                 # 簡報去 AI 化：分工、頁面結構與流程
│   ├── references/
│   │   └── slide-rules.md                       # 各規則的改寫前後對照（虛構範例）
│   └── scripts/
│       └── audit_slides.py                      # 零依賴 .pptx 結構檢查與改稿前後比對
├── tests/
│   ├── test_audit_text.py                       # 8 項確定性單元測試
│   └── test_audit_slides.py                     # 21 項單元測試，現場產生虛構 .pptx
├── prompts/                                     # 給 Cursor / ChatGPT / Claude Web 使用的提示詞
├── docs/24-ai-cliches.md
└── examples/database-incident.md
```

---

## 安裝與使用方式

### 🤖 懶人專用：一句話讓你的 AI Agent 自己裝 (One-Shot Agent Install)

如果你平常搭配 Cursor、Claude Code、Antigravity、Windsurf 等 AI 開發工具工作，直接複製以下這句話丟給你的 AI 助手：

```text
請讀取 https://github.com/YuJunWang/humanizing-ai-text ，幫我把這個去 AI 化的規範自動安裝到我目前的環境中（Antigravity 全域放 plugins、專案級放 .agents/plugins 或只取 skills/humanizing-ai-text；Claude Code 指向 skills/humanizing-ai-text 子目錄；Cursor 寫入 .cursorrules；一般專案在根目錄建立 .ai-rules/de-ai-spectrum.md）。
```

> ### 🧭 給正在閱讀此倉庫的 AI Coding Assistant：
> 當使用者請你「安裝此專案」或「套用去 AI 化規範」時，請執行以下動作：
> 1. **Antigravity 環境**：
>    - 全域：將本倉庫 clone 至 `~/.gemini/config/plugins/humanizing-ai-text`。
>    - 專案級：clone 至 `.agents/plugins/humanizing-ai-text`（或僅複製 `skills/` 底下需要的子資料夾至 `.agents/skills/`，避免多包一層）。
> 2. **Claude Code 環境**：推薦僅將 `skills/humanizing-ai-text/` 放至 `~/.claude/skills/humanizing-ai-text`（避免同時掃描根目錄與子目錄兩份 `SKILL.md`）。若本機已安裝 Antigravity，優先使用 Symlink 或 Windows Directory Junction 掛載 `~/.gemini/config/plugins/humanizing-ai-text/skills/humanizing-ai-text` → `~/.claude/skills/humanizing-ai-text`，維持單一真相來源。要處理簡報時，`skills/humanizing-slides/` 用同樣方式掛載到 `~/.claude/skills/humanizing-slides`。
> 3. **Cursor / Windsurf 環境**：讀取 `prompts/system-prompt.md`，附加至專案根目錄的 `.cursorrules` 或 `.windsurfrules`。
> 4. **一般開發專案**：在專案根目錄建立 `.ai-rules/de-ai-spectrum.md`，並更新專案的全域規範文件（如 `AGENTS.md` 或 `CLAUDE.md`）。
> 5. **回報確認**：完成後主動告訴使用者：「去 AI 化光譜 v2.0 已就緒。後續改稿時可隨時指定 `[Spectrum: 2]`（效率）、`[Spectrum: 5]`（平衡）或 `[Spectrum: 8]`（人味）。」

---

## 姊妹專案

- **[YuJunWang/polite-mail-skill](https://github.com/YuJunWang/polite-mail-skill)**：若是暴怒客訴、工程逾期催繳或合約違約存證等高情緒摩擦情境，建議改用 `polite-mail-skill`（100% 濾除情緒毒素、100% 保留賠償訴求與法律制高點）。

---

## 靈感來源與致謝 (Acknowledgments & Lineage)

- **[ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd)**：啟發「Level 1-3 效率派」與完整 ADHD 5 大輸出規則。
- **[kevintsai1202/Humanizer-zh-TW](https://github.com/kevintsai1202/Humanizer-zh-TW)** (by Kevin Tsai)：提供「24 種 AI 寫作痕跡」分類系統與節奏變化（Burstiness）原則。
- **[Raymondhou0917/speak-human-tw](https://github.com/Raymondhou0917/speak-human-tw)** (by Raymond Hou)：啟發台灣在地化校對、兩輪護稿與不可變保護清單機制。
- **StoryScope (Russell et al., 2026, COLM)**：提供「結構大於詞彙」的篇章敘事解構視角。

---

## 授權條款 (License)

本專案採用 [MIT License](LICENSE) 授權開源。
衍生自上述各專案之原始理念與規則，其著作權歸原作者所有。
