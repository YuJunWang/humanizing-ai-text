---
name: humanizing-slides
version: "1.0.0"
description: >
  Use when creating, rewriting, shortening or reviewing presentation slides in Traditional Chinese (.pptx, Google Slides,
  slide outlines), especially when a deck sounds like AI, has too many words, stacks a chapter label, headline, tagline
  and closing line on one page, or uses long slogan-like titles. Triggers: 「簡報去 AI 味」、「簡報字太多」、「標題太長」、
  「精簡簡報」、「副標要不要留」、「主管改簡報」、交稿前檢查簡報. For articles, emails, READMEs and speaker-note prose,
  use humanizing-ai-text instead.
---

# humanizing-slides

簡報的 AI 味多半出在結構：同一頁疊了小標、標題、副標和總結句，每一層都在說同一件事。做法是**先保住事實與限定條件，再讓每頁只剩一個標題和必要內容**。

這些規則整理自一家事務所的審稿習慣（同一位審稿者、兩個簡報系列），屬於**事務所偏好，不是所有簡報的通則**。使用者說不要哪一條，就關掉那一條。

## 用哪一個 skill

| 要處理的文字 | 用什麼 |
| :--- | :--- |
| 簡報畫面上的字、簡報大綱 | 本 skill |
| 講者備忘 | `humanizing-ai-text`，建議 L5 |
| 文章、信件、README、報告 | `humanizing-ai-text` |

`humanizing-ai-text` 把「簡報式條列」當成 AI 痕跡，也會檢查句長變化與縮水比例。這三項只用在文章和備忘；畫面文字本來就短、就是條列，照本 skill 處理。

## 一頁的樣子

| 位置 | 放什麼 |
| :--- | :--- |
| 標題 | 一個，名詞短語，約 20 字內。原本的章節小標夠清楚時，可以拿它當標題 |
| 副標 | 預設空白。只有拿掉後聽眾會少知道範圍或期間才放，而且只寫那件事 |
| 內容 | 圖、數字、短條列 |
| 頁底小字 | 來源、適用整頁的限定條件（例如「推估值，依國外資料換算」）。用「註：」或「來源：」開頭，腳本才不會當成總結句。只限定單一數字的，緊跟在那個數字後面 |
| 備忘 | 解說、轉場、從畫面移下來的句子、`[請補充：...]` |

章節小標（例如「03 / 執行成果」）和頁尾總結句不在這張表裡，所以改完的頁面上不會有。各規則的改寫前後對照見 `references/slide-rules.md`，動手改稿前先讀。

## 流程

1. **讀設定**：`~/.config/humanizing-slides/preferences.md` 存在就讀，裡面是使用者自己的偏好與要關掉的規則；不存在就照本 skill 做。
2. **跑檢查**（唯讀，不需安裝套件）：
   ```powershell
   python "<skill-dir>/scripts/audit_slides.py" --file "<deck.pptx>"
   ```
   要關掉的規則用 `--disable kicker,footer_line`。結果都是提醒：腳本依位置與字級推測，會有誤判。沒有 Python 或不是 `.pptx` 時，照上面的表逐頁看，並說明沒跑腳本。
3. **先列矛盾**：比對各頁的數字、名稱、圖與文字，畫面和備忘都要看。遇到對不上的地方：
   - 可以提問：先問使用者，再改那一處。
   - 不能提問：兩邊的數字或名稱都保留，在回報最前面列出頁碼與兩種說法。矛盾出現在標題裡時，標題照樣縮短，數字留著。
4. **逐頁改寫**：另存新檔，不動原檔。刪任何一句前，先看它有沒有限定詞、數字或來源；有就先移到頁底小字或備忘，再刪。只搬幾句到備忘時直接搬，整份備忘要改寫才用 `humanizing-ai-text`。沿用原本的字型、字級與版面；使用者要求可以直接上台時才調整，並在回報說明。
5. **統一頁名**：同類頁面用同一個頁名，例如每一頁案例都叫「參考案例」，案例名稱放進內容。
6. **比對前後**：
   ```powershell
   python "<skill-dir>/scripts/audit_slides.py" --file "<after.pptx>" --before "<before.pptx>"
   ```
   `lost_qualifier` 逐項補回小字或備忘；`new_number` 逐項找到來源，找不到就拿掉；`lost_number` 和 `removed_page` 逐項確認是刻意刪的。
   能轉成圖片就逐頁看過，確認沒有溢出、重疊或不自然的空白。
7. **回報**，依序寫：
   - 還沒解決的矛盾（沒有就寫「無」）
   - 逐頁：改後標題、刪掉的句子、移到小字或備忘的句子
   - 仍保留的副標與理由
   - 腳本還有哪些提醒，為什麼不改

## 必須守住的事

- 「國外資料」「推估」「不含某項」「尚未完成」「待檢核」這類限定詞，改完一定還找得到，在畫面、小字或備忘都可以。這條比精簡優先，也不能關掉。
- 不補編數字、來源或案例。缺資料就在備忘寫 `[請補充：...]`，並列進回報。
- 使用者或主管要求「副標全刪」時，照刪，但句子裡的限定條件仍要移到小字或備忘，並告訴使用者移到哪裡。封面的第二行和案例名稱不算副標，保留。
