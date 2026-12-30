# Humanizing AI Text

把 AI 寫的草稿改成讀起來像人寫的繁體中文。文章、信件和簡報都能處理，並附上檢查腳本，不必安裝第三方套件。

[![Version: 2.1.0](https://img.shields.io/badge/Version-2.1.0-0EA5E9.svg)](#版本紀錄)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/YuJunWang/humanizing-ai-text/pulls)

可用於 Antigravity、Claude Code、Cursor、Windsurf，以及 ChatGPT 和 Claude 網頁版。

---

## 先選要用哪一個

| 要處理的文字 | 用哪一個 | 常見問題 |
| :--- | :--- | :--- |
| 文章、信件、README、報告、講者備忘 | `humanizing-ai-text` | 「在此背景下」「不僅僅是……更是……」這類套話、中國用語、說教式結尾 |
| 簡報畫面上的字、簡報大綱 | `humanizing-slides` | 一頁疊好幾層標題、條列裡過度解釋 |

兩個 skill 的處理順序相同：**先保住事實，再清掉 AI 味，最後才調語氣。** 缺資料時標 `[請補充：...]`，不自己編。

只在提示詞加一句「請像人類一樣自然對話」，模型常會改成滿篇「老實說」「坦白講」，讀起來更怪。所以這裡用具體的規則和改寫對照，不靠一句口號。

---

## 安裝

### 交給 AI 助手安裝

把這句話貼給你的 AI 助手：

```text
請讀取 https://github.com/YuJunWang/humanizing-ai-text 的 README，依「給 AI 助手的安裝步驟」，把 humanizing-ai-text 和 humanizing-slides 安裝到我目前的環境。
```

### 自己安裝（Claude Code）

先把 repo 下載到固定的位置，再把兩個 skill 連結過去。之後在 repo 執行 `git pull` 就能更新。

macOS／Linux：

```bash
git clone https://github.com/YuJunWang/humanizing-ai-text.git ~/humanizing-ai-text
mkdir -p ~/.claude/skills
ln -s ~/humanizing-ai-text/skills/humanizing-ai-text ~/.claude/skills/humanizing-ai-text
ln -s ~/humanizing-ai-text/skills/humanizing-slides ~/.claude/skills/humanizing-slides
```

Windows PowerShell：

```powershell
git clone https://github.com/YuJunWang/humanizing-ai-text.git "$HOME\humanizing-ai-text"
New-Item -ItemType Directory -Force "$HOME\.claude\skills"
New-Item -ItemType Junction -Path "$HOME\.claude\skills\humanizing-ai-text" -Target "$HOME\humanizing-ai-text\skills\humanizing-ai-text"
New-Item -ItemType Junction -Path "$HOME\.claude\skills\humanizing-slides" -Target "$HOME\humanizing-ai-text\skills\humanizing-slides"
```

### 不安裝，直接貼提示詞

- 改一段文字：複製 [prompts/quick-instruction.md](prompts/quick-instruction.md)，貼到 ChatGPT 或 Claude 網頁版。
- 長期使用：把 [prompts/system-prompt.md](prompts/system-prompt.md) 放進 Custom Instructions 或專案指示。

這兩份提示詞只處理文章，簡報目前沒有網頁版提示詞。

### 給 AI 助手的安裝步驟

1. **Antigravity**
   - 全域：clone 到 `~/.gemini/config/plugins/humanizing-ai-text`，兩個 skill 會一起裝好。
   - 專案級：clone 到 `.agents/plugins/humanizing-ai-text`，或只把 `skills/` 底下需要的資料夾複製到 `.agents/skills/`。
2. **Claude Code**：把 `skills/humanizing-ai-text` 和 `skills/humanizing-slides` 分別連結到 `~/.claude/skills/` 底下的同名資料夾。不要連結整個 repo，否則根目錄和子目錄的 `SKILL.md` 會重複載入。本機已有 Antigravity 版本時，直接連結到那一份，不要再 clone。
3. **Cursor／Windsurf**：把 `prompts/system-prompt.md` 的內容加到專案的 `.cursorrules` 或 `.windsurfrules`。
4. **其他專案**：建立 `.ai-rules/de-ai-spectrum.md`，並在 `AGENTS.md` 或 `CLAUDE.md` 加上指引。
5. **回報**：告訴使用者裝了哪些 skill、放在哪裡，以及可以用 `[Spectrum: 2]`（效率）、`[Spectrum: 5]`（平衡）、`[Spectrum: 8]`（情感）指定語氣。

---

## 怎麼用

直接用平常的話說就好：

```text
幫這封信去 AI 味，要寄給主管。
用 [Spectrum: 2] 改寫這份 SOP。
這份簡報解釋太多，幫我精簡。
比對這兩份簡報，看改稿時有沒有漏掉限定條件。
```

---

## 文章：去 AI 化光譜 (The De-AI Spectrum)

交辦清單要快，檢討紀錄要有人味，兩者不該用同一種語氣。用 `[Spectrum: 1-10]` 指定：

| 級別 | 風格 | 寫法 | 適合 |
| :--- | :--- | :--- | :--- |
| **1–3** | ⚡ 效率派（ADHD 友善） | 行動開頭、一步一編號、不岔題、寫明進度與確切時間、結尾給 2 分鐘內能開始的一步 | PR 說明、SOP、修復紀錄、交辦 |
| **4–7** | ⚖️ 平衡派 | 先用 1–2 句交代脈絡或結論，複雜資訊才條列 | 跨部門信件、產品更新、進度報告 |
| **8–10** | 🎭 情感派 | 不用粗體、清單和 Emoji，用完整段落寫具體細節與立場 | 技術心得、團隊檢討、社群貼文、致歉信 |

沒指定時，skill 會依文體選預設級別。超過 800 字的長文會先列出問題，等你確認才改。

### 同一起資料庫事故的三種寫法

**原始事實**：今天（週五）12:00 促銷上線，Redis 快取被打穿，幾萬筆請求同時打進 PostgreSQL，CPU 飆到 98%，首頁延遲從 0.3 秒升到 3.4 秒。後端在 12:30 補上查詢互斥鎖，並把統一 10 分鐘的快取過期時間打散為 8–12 分鐘，延遲降回 0.3 秒。前端要在 15:00 前確認 Sentry 錯誤率歸零；團隊下午補跑壓測，因應明天的高峰。

#### ❌ AI 原稿
> 在這個瞬息萬變的數位時代，系統的穩定性不僅僅是技術指標，更是企業維持競爭力至關重要的一環。本次首頁延遲問題的優化過程中，我們致力於賦能架構彈性，透過深入探討快取機制與資料庫查詢效能，提供無縫且強大的操作體驗。總結來說，面對未來的挑戰與展望，我們將持續監控各項指標，以確保服務質量。

#### ⚡ Level 2 效率派
> 請前端團隊在今天（週五）15:00 前，完成首頁修復後的驗收並回報結果（目前進度：後端已於 12:30 修復完成）。
>
> 1. 開啟 Sentry 首頁錯誤面板，確認 12:30 後的逾時錯誤率是否歸零。
> 2. 重新載入正式環境首頁，確認回應時間維持在 0.3 秒左右。
> 3. 在事故群組回報驗收結果（異常直接貼錯誤截圖與連結）。
>
> 背景（供留存）：12:00 促銷流量打穿 Redis 快取，導致 PostgreSQL CPU 飆到 98%、首頁延遲升至 3.4 秒；已補上查詢互斥鎖並將快取過期時間打散為 8–12 分鐘，延遲已降回 0.3 秒。
>
> 你現在的第一步：點開 Sentry 首頁錯誤面板，確認 12:30 後沒有新的逾時紀錄。

#### ⚖️ Level 5 平衡派
> 今天中午 12:00 促銷上線時，首頁載入一度卡到 3.4 秒。緊急排查後確認是 Redis 快取被打穿，幾萬筆請求同時衝進 PostgreSQL，資料庫 CPU 直接飆到 98%。
>
> 我們在 12:30 完成修復，目前進度如下：
> - 補上了查詢互斥鎖，並把快取過期時間從統一 10 分鐘打散成 8–12 分鐘。
> - 首頁回應時間已降回原本的 0.3 秒。
> - 今天下午 15:00 前要請前端協助確認 Sentry 錯誤率歸零，團隊下午會完成壓測，避免明天流量高峰再炸一次。

#### 🎭 Level 8 情感派
> 今天中午 12:00 促銷一開，首頁差點整組報銷。
>
> 幾萬筆查詢瞬間把 Redis 快取衝垮，全數灌進 PostgreSQL，資料庫 CPU 直接飆到 98%，首頁卡到 3.4 秒。還好 12:30 趕緊補上漏掉的查詢互斥鎖，順手把統一 10 分鐘的快取過期時間打散到 8–12 分鐘，回應時間總算壓回原本的 0.3 秒。
>
> 現在就等前端下午三點前看一眼 Sentry 確認錯誤歸零，我們下午還要補跑壓測，畢竟明天還有一波高峰。今晚先別高興太早，等壓測穩了再準時下班。

逐段點評見 [examples/database-incident.md](examples/database-incident.md)，AI 寫作痕跡的完整分類見 [docs/24-ai-cliches.md](docs/24-ai-cliches.md)。

---

## 簡報：一頁一個標題，一條一個事實

簡報的 AI 味多半不在用詞，而在疊層和過度解釋。下面是虛構範例：

| 問題 | 改前 | 改後 |
| :--- | :--- | :--- |
| 標題像口號 | 夜裡也有光：延長開放，讓知識不打烊 | 夜間開放試辦 |
| 換句話重說 | 座位不足，也就是讀者來了卻找不到位子 | 座位不足：晚間 7 點後滿座 |
| 自我評價 | 入館人次增加 18%，成效相當亮眼 | 入館人次 +18% |
| 刪掉限定條件 | 年度經費 80 萬元，不含人事費 | 年度經費 80 萬元（不含人事費） |

- **刪之前先問**：拿掉這半句，聽眾會少知道什麼？不會少的，移到備忘或刪掉。操作步驟和安全規定逐步保留。
- **限定條件優先於精簡**：「推估」「不含某項」「尚未核定」這類字，改完一定要找得到。
- **規則可以關掉**：規則整理自一家事務所的審稿習慣，並對照公開研究，不是所有簡報的通則。

完整對照與依據見 [slide-rules.md](skills/humanizing-slides/references/slide-rules.md)。

---

## 檢查腳本

只需要 Python 3.8 以上。兩支腳本都不會改動你的檔案。

```bash
# 文章：檢查用語、句型與標點
python skills/humanizing-ai-text/scripts/audit_text.py --file draft.md --level 5

# 文章：再比對原稿字數，避免改稿時刪過頭
python skills/humanizing-ai-text/scripts/audit_text.py --file draft.md --level 8 --orig-chars 1200

# 簡報：檢查疊層、長標題與過度解釋
python skills/humanizing-slides/scripts/audit_slides.py --file deck.pptx

# 簡報：比對改稿前後，列出消失的限定詞與變動的數字
python skills/humanizing-slides/scripts/audit_slides.py --file after.pptx --before before.pptx
```

| | `audit_text.py` | `audit_slides.py` |
| :--- | :--- | :--- |
| 結果的意思 | 錯誤要改，警告由人判斷 | 全部只是提醒，由人判斷 |
| 結束碼（exit code） | 有錯誤時為 1 | 檢查完成為 0，參數錯誤或讀不到檔案為 2 |
| 讀不到的內容 | 會略過程式碼、網址與 frontmatter | 圖片裡的字讀不到，也不會提醒 |

兩支都能加 `--format json`。簡報腳本可用 `--disable kicker,footer_line` 關掉個別規則。

修改腳本後請跑測試：

```bash
python tests/test_audit_text.py
python tests/test_audit_slides.py
```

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

## 版本紀錄

**v2.1**
- 新增 `humanizing-slides`，處理簡報的疊層標題與過度解釋。
- 新增 `audit_slides.py`，可檢查 `.pptx` 並比對改稿前後。
- `humanizing-ai-text` 的規則沒有改動。

**v2.0**
- `SKILL.md` 只留主流程，細節拆到 3 份 `references/`，需要時才讀。
- 新增 `audit_text.py`，檢查中國用語、AI 句型、標點、句長變化與刪減比例。
- 新增敘事結構的改寫規則，處理過度圓滿的結尾、說教和兩面討好的結論。
- 兩岸用語分成「一律替換」和「看語境判斷」兩級，避免誤改「效能優化」這類工程用語。
- 長文改成先列問題、確認後再改。

---

## 姊妹專案

[polite-mail-skill](https://github.com/YuJunWang/polite-mail-skill)：把帶著情緒的信改成正式信函，並保留訴求。客訴、催繳、違約通知這類信件請用它。

---

## 靈感來源與致謝

- [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd)：Level 1–3 的 5 條規則取自這個專案。
- [kevintsai1202/Humanizer-zh-TW](https://github.com/kevintsai1202/Humanizer-zh-TW)（Kevin Tsai）：24 種 AI 寫作痕跡的分類與句長變化原則。該專案後來已擴充為 31 項。
- [Raymondhou0917/speak-human-tw](https://github.com/Raymondhou0917/speak-human-tw)（Raymond Hou）：台灣用語校對、兩輪改稿與保護清單。
- [StoryScope](https://arxiv.org/abs/2604.03136)（Russell 等人，2026）：研究 AI 小說的敘事特徵，啟發本專案檢查文章結構，而不只檢查用詞。

---

## 授權

[MIT License](LICENSE)。衍生自上述專案的理念與規則，著作權歸原作者所有。
