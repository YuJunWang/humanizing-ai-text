# Humanizing AI Text

專為繁體中文設計的去 AI 八股味與動態語氣調控工具。拒絕機械式的對稱排比，告別空洞的學術虛詞，並內建零依賴確定性稽核腳本。

[![Version: 2.0.0](https://img.shields.io/badge/Version-2.0.0-0EA5E9.svg)](#v20-升級重點)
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

滿篇的「在此背景下」、「深入探討」，隨處可見「不僅僅是……更是……」的對稱句型。這類文字看似客氣完整，實際讀起來卻非常疲勞。

過去常見的解法，多半只是在提示詞裡加上「請像人類一樣自然對話」，結果模型反而開始瘋狂在開頭塞「老實說」、「坦白講」。這種刻意的偽裝，讀起來更尷尬。

這套工具的核心順序很單純：**先保住事實 → 再清掉 AI 味與敘事套路 → 最後才依情境調節語氣。**

---

## v2.0 升級重點

- **輕量主控台 + 單層參考庫**：將原本 54 行純口號式規範拆分為精簡 `SKILL.md` 與 3 份單層 `references/`（皆含頂部 `Content List`），按需載入不浪費 Token。
- **零依賴確定性稽核腳本**：新增 `skills/humanizing-ai-text/scripts/audit_text.py`（純 Python 3.8+ 標準庫），自動攔截中國用語、AI 八股句型、標點引號錯誤、L8–10 硬禁令違規，並計算句長變化（Burstiness CV / Fano Factor）與長文防縮水指標。
- **敘事架構解構（StoryScope 2026）**：不再只洗字詞，補齊打破單線性安全收束、道德說教閉環與 RLHF 兩面討好結論的結構反制規則。
- **兩岸詞彙分級表**：區分 **Tier 1 必換中國用語（60+ 組）** 與 **Tier 2 語境判斷詞**（例如工程語境的「效能優化」、「數據分析」不誤殺）。
- **智慧分流與護稿模式**：短文且文體明確時自動套用預設刻度快速出稿；長文（> 800 字）自動啟動兩輪診斷護稿，並以 `[請補充：...]` 標示缺漏佐證，絕不擅自捏造。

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

這是一段開發場景的文字對比（更多案例請參閱 [examples/database-incident.md](examples/database-incident.md)）。

### ❌ 原始 AI 生成內容 (典型的 AI 八股體)
> 在這個瞬息萬變的數位時代，系統的穩定性不僅僅是技術指標，更是企業維持競爭力至關重要的一環。本次首頁延遲問題的優化過程中，我們致力於賦能架構彈性，透過深入探討快取機制與資料庫查詢效能，提供無縫且強大的操作體驗。總結來說，面對未來的挑戰與展望，我們將持續監控各項指標，以確保服務質量。

### ⚡ Level 2 效率派改寫 (直切要點，低認知負荷)
> 1. 首頁載入時間已由 3.4 秒降回 0.3 秒。
> 2. 根因：促銷流量湧入，造成 Redis 快取穿透並拖垮資料庫。
> 3. 已上線措施：加上查詢互斥鎖，並打散快取失效時間。
> 4. 下一步：請前端在下午三點前確認 Sentry 錯誤率是否歸零。

### ⚖️ Level 4 平衡派改寫 (專業溫潤，結構清楚)
> 昨天促銷活動開跑時，首頁一度卡住快四秒。我們緊急排查後，發現是 Redis 快取被打穿，導致幾萬筆請求全塞進資料庫。
>
> 目前處理進度如下：
> - 補上了查詢互斥鎖，並將快取過期時間隨機打散。
> - 首頁回應時間已降回 0.3 秒，伺服器負載恢復平穩。
> - 團隊會在今天下午完成壓測，確保明天的流量高峰不再發生類似狀況。

### 🎭 Level 8 情感派改寫 (真實人味，具體細節)
> 昨天中午首頁差點整組報銷。
>
> 促銷一開，Redis 快取直接被幾萬個使用者瞬間衝垮，資料庫 CPU 當場飆到滿載。排查時手都在抖，還好在活動結束前及時補上漏掉的快取鎖。
>
> 剛把修復版本推上正式環境，現在首頁總算順了。今天大家先準時下班，這筆帳下週再來慢慢算。

---

## 確定性稽核腳本與測試

不需要安裝任何第三方套件，只要有 Python 3.8+ 就能跑：

```bash
# 稽核草稿（level 1-10；Error 會回傳 Exit Code 1）
python skills/humanizing-ai-text/scripts/audit_text.py --file draft.md --level 5

# 長文防縮水檢查 + JSON 輸出
python skills/humanizing-ai-text/scripts/audit_text.py --file draft.md --level 8 --orig-chars 1200 --format json

# 執行單元測試
python tests/test_audit_text.py
```

腳本會先遮罩 YAML frontmatter、程式碼區塊、行內 code 與 URL，避免技術文件誤報。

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
├── tests/
│   └── test_audit_text.py                       # 8 項確定性單元測試
├── prompts/                                     # 給 Cursor / ChatGPT / Claude Web 使用的提示詞
├── docs/24-ai-cliches.md
└── examples/database-incident.md
```

---

## 安裝與使用方式

### 🤖 懶人專用：一句話讓你的 AI Agent 自己裝 (One-Shot Agent Install)

如果你平常搭配 Cursor、Claude Code、Antigravity、Windsurf 等 AI 開發工具工作，直接複製以下這句話丟給你的 AI 助手：

```text
請讀取 https://github.com/YuJunWang/humanizing-ai-text ，幫我把這個去 AI 化的規範自動安裝到我目前的專案中（若是 Antigravity 請放入 plugins，若是 Cursor 請寫入 .cursorrules，若是 Claude Code 請加入技能，若是通用專案請在根目錄建立 .ai-rules/humanizer.md）。
```

> ### 🧭 給正在閱讀此倉庫的 AI Coding Assistant：
> 當使用者請你「安裝此專案」或「套用去 AI 化規範」時，請執行以下動作：
> 1. **Antigravity 環境**：將本倉庫 clone 至全域外掛目錄 `~/.gemini/config/plugins/humanizing-ai-text`，或專案目錄 `.agents/skills/humanizing-ai-text`。
> 2. **Claude Code 環境**：將本倉庫 clone 至 `~/.claude/skills/humanizing-ai-text`，或將根目錄 `SKILL.md` 連同 `skills/humanizing-ai-text/` 放入專案。
> 3. **Cursor / Windsurf 環境**：讀取 `prompts/system-prompt.md`，附加至專案根目錄的 `.cursorrules` 或 `.windsurfrules`。
> 4. **一般開發專案**：在專案根目錄建立 `.ai-rules/de-ai-spectrum.md`，並更新專案的全域規範文件（如 `AGENTS.md` 或 `CLAUDE.md`）。
> 5. **回報確認**：完成後主動告訴使用者：「去 AI 化光譜 v2.0 已就緒。後續改稿時可隨時指定 `[Spectrum: 2]`（效率）、`[Spectrum: 5]`（平衡）或 `[Spectrum: 8]`（人味）。」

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
