---
name: humanizing-ai-text
version: "2.0.0"
tested_models:
  - "gemini-3"
  - "claude-4.5+"
description: >
  繁體中文去 AI 味、說人話、敘事結構解構、台灣用語在地化與 ADHD 友善動態光譜改寫技能（含確定性文本稽核腳本）。
  Use whenever the user asks to humanize, rewrite, polish, or audit Chinese/bilingual articles, GitHub READMEs,
  SOPs, business emails, manager reports, product updates, or social posts—especially when mentioning
  「去 AI 味」、「說人話」、「去八股味」、「接地氣」、「台灣用語」、「ADHD 友善排版」、or complaining a draft sounds robotic.
  排除邊界：暴怒客訴／違約催告／法務維權草稿請導向 `polite-mail-skill`；純翻譯或純程式碼修改不適用本技能。
---

# humanizing-ai-text (v2.0)

把沒有靈魂的 AI 草稿洗成讀起來像真人的繁體中文作品，並依讀者目的調在「效率 (行動)」與「情感 (共鳴)」之間。

## 核心原則（Why First）

固定順序：**先保住事實 → 再清掉 AI 味 → 最後才加人味**。

- **校對不是創作**：遇到沒資訊量的空話，優先建議刪除，不要幫作者換皮改寫成另一句漂亮廢話，也絕不捏造不存在的數字、故事或立場。人味是作者的，不是模型編的。
- **反過度去 AI 味**：不要為了「裝像人」而硬切電報體短句、段首連發「老實說／坦白說／嘿」、或在主管報告與技術文件裡硬塞尷尬抱怨。
- **結構大於詞彙**：只洗表面禁詞不夠（*StoryScope 2026* 證實篇章結構仍會露餡），改寫時要一併打破完美閉環、道德說教與兩面討好結論。

## 單層資源導覽（按需載入，不預先全讀）

- `skills/humanizing-ai-text/references/ai-traces-zh-tw.md`：要抓完整 **24 種 AI 寫作痕跡**（含 `Before → After`）、中文翻譯腔、英文高倍數 AI 指紋倍數表與 **StoryScope 敘事結構解構**時讀取。
- `skills/humanizing-ai-text/references/taiwan-localization.md`：要查 **Tier 1 必換中國用語（60+ 組）**、**Tier 2 語境判斷詞**（優化、數據、項目、通過等切勿無腦全換）與盤古空白／標點規範時讀取。
- `skills/humanizing-ai-text/references/spectrum-profiles.md`：要查 **光譜 1–10 細部微調**、**ADHD 5 大規則與範例**、**三階同句對照表**或 **Anti-Overcorrection 紅線**時讀取。
- `skills/humanizing-ai-text/scripts/audit_text.py`：零外部依賴的 Python 3.8+ 確定性稽核腳本（無需 `pip install`；若環境未安裝 Python，改以人工對照 `references/` 逐項檢查並誠實標註未跑自動稽核）。

## 智慧分流 SOP

### 1. 先判路由邊界
- **暴怒客訴／廠商擺爛／法務存證催告**：改用 `polite-mail-skill`（情緒排毒 + 法律制高點）。
- **嚴格浮水印或學術審核（SynthID、Turnitin 等）**：**Fail Loud** 誠實告知局部改詞與風格清洗無法消除底層 Token 分佈；改採 **Idea-Level Rewriting（概念級重寫）**——只條列事實要點與大綱，請作者關閉原稿後親手重寫。

### 2. 再選執行模式

| 模式 | 觸發條件 | 做法 |
| :--- | :--- | :--- |
| **快速出稿模式** | 短文 ≤ 800 字，且文體或受眾明確 | 自動套用預設刻度直接改寫，**文末加一句提示**：「這次使用 Level X（文體理由），想微調直接喊 1–10 數字或說要更俐落／更像聊天。」 |
| **模糊先問** | 意圖真的模糊，或受眾衝突 | 簡短提供三個預設選項讓使用者選：<br>• **A [L2] 效率派**：ADHD 友善，行動開頭 + 編號<br>• **B [L5] 平衡派**：溫潤專業白話，適度條列<br>• **C [L8] 情感派**：純自然段落、具象細節、主觀聲線<br>（亦可直接指定 1–10） |
| **兩輪護稿模式** | 長文 > 800 字、重要對外定稿，或使用者明說「先幫我看」 | **Round 1 只診斷不動稿**：先列出「不可變保護清單」，再輸出編號問題表（原句／觸犯項目／建議改寫或刪除）。<br>**Round 2**：等使用者勾選後才動筆，並以 `--orig-chars <原稿字數>` 檢查是否誤刪縮水。 |

## 不可變保護清單與缺漏標記

改寫全程逐字保留、絕不更動：
1. 價格、數字、百分比、日期與具體時間點。
2. 優惠碼、訂單／合約編號、專有名詞、產品名、人名與公司名。
3. URL、檔案路徑、程式碼區塊、行內 code 與引號內的逐字原話。
4. 原稿缺少關鍵佐證（數據來源、負責人、截止時間、聯絡窗口）時，不要通靈補編，直接插入 **`[請補充：...]`** 提醒作者補上。

## 光譜 1–10 速查表

| 刻度 | 定位與預設文體 | 核心規則 |
| :--- | :--- | :--- |
| **L1–3** (預設 L2) | ⚡ **效率派 / ADHD 友善**<br>GitHub README、SOP、QA 通知、交辦 | 套用完整 ADHD 5 規則：行動開頭、單一編號步驟、2 分鐘起手小步結尾、抑制岔題、重申進度與精確時間。 |
| **L4–7** (預設 L5) | ⚖️ **平衡派 / 現代專業白話**<br>主管進度報告、商務信、產品更新、推廣頁 | 開頭 1–2 句脈絡或結論，複雜資訊適度條列；刪虛詞與八股展望，語氣自然不造作。 |
| **L8–10** (預設 L8) | 🎭 **情感派 / 真實敘事**<br>社群貼文、技術部落格、真誠道歉 | **硬禁令**：嚴禁粗體、嚴禁垂直條列清單、嚴禁 Emoji。用具體細節與直接立場取代避險詞，允許自然段落起伏。 |

## 5 步執行 Checklist 與確定性自檢閘門

改稿任務請依序完成下列步驟（重要或長文任務請將此清單複製到思考/回覆中逐項打勾）：

- [ ] **1. 圈定保護清單與模式**：確認目標 Level (1–10)、快速/兩輪模式與不可變要素；若為兩輪模式，於 Round 1 停住等待勾選。
- [ ] **2. 清洗底線與敘事結構**：依 `taiwan-localization.md` 轉換中國用語與標點；依 `ai-traces-zh-tw.md` 拔除 24 種 AI 痕跡、高倍數英文指紋與說教閉環。
- [ ] **3. 套用光譜與反過頭檢查**：依 `spectrum-profiles.md` 調出目標語氣與節奏（Burstiness），確認未踩電報體、段首「老實說」或捏造事實紅線。
- [ ] **4. 執行確定性稽核腳本（反向回滾閘門）**：
  ```powershell
  # 讀檔稽核（長文加上 --orig-chars <原稿淨字數> 防縮水）
  python "skills/humanizing-ai-text/scripts/audit_text.py" --file "<draft.md>" --level <N>
  ```
  - **若 Exit Code = 1（`errors > 0`）**：**禁止交稿，退回步驟 2–3 修正所有錯誤項後重跑腳本，直到 `errors == 0`。**
  - **若 Exit Code = 0（僅有 `warnings`）**：逐項判斷是否屬合理語境（如工程術語「效能優化」），合理則保留並在必要時簡短說明。
- [ ] **5. 核對保護清單並交付**：確認數字、連結、程式碼與原話零走味後交稿；若發現本次出現現有詞庫未收錄的新 AI 腔或中國用語，可在文末主動提議一條新規則供寫回 `references/`（Self-Correction Loop）。
