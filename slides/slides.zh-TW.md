---
layout: research
slideId: cover
locale: zh-TW
theme: default
routerMode: hash
colorSchema: light
aspectRatio: 16/9
fonts:
  provider: none
title: chat-bridge · 台美股投資研究
appearance: ink
composition: cover
---

# 哪些市場消息<br><span class="cover-accent">跟我的持股有關?</span>

<p class="lead">台美股市場事件搜尋與投資組合配置評估</p>

---
layout: research
slideId: workflow
locale: zh-TW
---

# 從持股提問到配置預覽

> 聯準會最近的利率決策和大廠 AI 支出，跟我手上的台積電與 0050 有什麼關係？

<div class="summary-grid">
<section><h2>帶入持股</h2><p>提問時，系統會帶入目前的持股與配置規則。</p></section>
<section><h2>查閱引用</h2><p>展開來源清單，可以看到引用的文件名稱、段落標題和事件日期。</p></section>
<section><h2>預覽配置</h2><p>需要調整時，可以請模型提出目標權重。先看差異，再決定是否採用。</p></section>
</div>

---
layout: research
slideId: corpus
locale: zh-TW
---

# 每個市場事件整理成一份檔案

<div class="case-grid">

<div>

<div class="display-stat"><span>71 份</span><p>內文記下發生了什麼、涉及哪些標的</p></div>

<p class="caption">消息來源如何解讀市場變動，收盤價和漲跌幅另放在行情表，範例匯入後有 316 個段落。</p>
</div>

<div>

**檔頭**保留事件日、標的、分類、關鍵字組和來源。

**內文**分成事件的事實、報導中的行情與股市浮動歸因、相關標的。

**行情表**另附收盤價和漲跌。來源有記載的歸因保留出處。

</div>
</div>

---
layout: research
slideId: normalization
locale: zh-TW
---

# 讓搜尋認得出台股用語

| 原始寫法 | 進有效資料或搜尋時的做法 |
| --- | --- |
| 1774.18 億元 | 保留幣別與精度，寫成 NT$177.418 billion。 |
| 升息 1 碼 | 寫成 0.25 個百分點，保留原文的時間與條件。 |
| 費半 | 查詢時一併找「費城半導體指數」與 SOX。 |
| 央行 | 保留原詞，依問題和來源判斷指的是哪個機構。 |

<p class="caption">同一概念的中英名稱與代號成組管理，避免自動展開有歧義的詞。</p>

---
layout: research
slideId: ingest
locale: zh-TW
composition: diagram
---

# 文字切段後還能找到原本的來源

切段時保留 Markdown 和 Word 的標題路徑，PDF 則保留頁碼。重新匯入時，以 SHA-256 比對檔案內容，跳過未變更的檔案。

---
layout: research
slideId: hybrid
locale: zh-TW
composition: diagram
---

# 向量搜語意，全文索引找關鍵字

向量搜尋用 bge-m3 和 pgvector 找語意相近的段落。全文搜尋先用 jieba 斷詞，再透過 PostgreSQL 查公司名、代號和別名。一般查詢兩路各取 20 個候選，再用 RRF 合併排名。

---
layout: research
slideId: failure
locale: zh-TW
appearance: ink
composition: scene
---

# 漏掉利率的案例

同一題問到**利率、AI 資本支出、台積電、0050、美股科技指數和機構看法**。

用整句問題查，只把排名前 8 的段落交給模型。9 筆應該找到的利率來源，卻一筆都沒進去。

---
layout: research
slideId: retrieval
locale: zh-TW
appearance: ink
composition: scene
---

# 讓每個子題各自找證據

原題先保留前 8 段，再做一次較廣的搜尋，取前 30 段。

接著最多拆成 8 個子題，各查前 8 段。最後合併結果，同一段只留一次。

**合併時去重。** 每個子題原本找到的證據會留在結果裡。

<p class="caption">右側切換「拆題後」，看利率這一組會補回哪些資料。</p>

---
layout: research
slideId: evaluation
locale: zh-TW
composition: diagram
---

# 換 7 題再測，拆題還有沒有用？

事先標出每題應命中的資料，共 25 筆新聞和 3 張行情表，再比對實際送進模型的結果。

---
layout: research
slideId: held-out-questions
locale: zh-TW
composition: diagram
---

# 七個保留題問了什麼？

原本那題同時問六個面向，9 筆利率來源一筆都沒進前 8 段。這 7 題換了主題和問法，用來檢查哪些證據仍可能漏查，以及資料不足時會怎麼回答。

---
layout: research
slideId: tradeoffs
locale: zh-TW
composition: diagram
---

# 最後為什麼選拆題

我把搜尋結果拉到 50 段，還是找不到利率新聞。

換 bge-reranker-v2-m3 重排，暖機後每題約多 36 秒，嚴重影響 UX。

最後改成每個子題各自查，多一次模型呼叫，找回了 9 筆利率來源中的 7 筆。

---
layout: research
slideId: grounding
locale: zh-TW
---

# 把搜尋和回答分開評估

<div class="case-grid">

<div>

<div class="display-stat"><span>14 份</span><p>7 題 × 兩個回答程式</p></div>

</div>

<div>

**先看有沒有漏答。** 14 份回答裡，10 份答到所有重點，4 份各漏一項，這些缺漏都能追到沒有送進模型的來源。

**再核對答案的數字。** 約 200 個數值逐一對回來源，沒有發現數字抄錯。有一份回答把兩個比較時段的先後說反了。

</div>
</div>

---
layout: research
slideId: proposal
locale: zh-TW
---

# 投資組合調整預覽

1. AI 提出各標的新比例，附上調整理由和引用來源
2. 列出每項增加或減少多少，後端檢查加總是否為 100%，以及有沒有超過使用者設定的單一標的配額上限
3. 使用者確認後，才更新配置設定

---
layout: research
slideId: controls
locale: zh-TW
---

# 模型做配置提案，使用者決定是否採用

使用者接受後，後端會確認提案仍待處理，再於同一筆資料庫交易中更新目標權重和提案狀態。

<div class="summary-grid">
<section><h2>收到哪些資料</h2><p>CLI 收到問題、搜尋段落和持股資料。聊天執行器依各 CLI 的方式限制工具。</p></section>
<section><h2>誰負責驗證</h2><p>後端提供來源清單、固定聲明和數值。提案格式錯誤時，仍可保留文字回答。</p></section>
<section><h2>誰負責套用</h2><p>後端驗證提案仍待處理。使用者確認後，才在交易內更新目標權重。</p></section>
</div>

---
layout: research
slideId: operations
locale: zh-TW
composition: diagram
---

# 行情和模型回覆各走自己的路

使用者透過自己的 Claude Code 或 Codex 帳號取得回答。聊天回答與提案走 SSE，行情更新走 Socket.IO。台股昨收缺值時，可用 FinMind 與交易所公開資料補足。

<p class="caption">前端用 oRPC 和 Zod 檢查資料合約，由 TanStack Query 做伺服端狀態機管理。</p>

---
layout: research
slideId: delivery
locale: zh-TW
---

# 我怎麼驗收 AI 協作的成果

<div class="summary-grid">
<section><h2>實作前</h2><p>用 Spec Kit 寫清楚需求、套件選型依據和驗收條件</p></section>
<section><h2>實作時</h2><p>實作與審查分開，缺少規格的程式變更，由 Claude Code hook 攔下</p></section>
<section><h2>交付前</h2><p>用固定題檢查，這次搜尋有沒有退步，再用保留題驗證，並人工核對回答與來源。</p></section>
</div>

<p class="caption">同一案例留了輸入、命中證據和答案，面試可回到原始紀錄說明。</p>

---
layout: research
slideId: limits
locale: zh-TW
---

# 現場示範｜從市場消息到配置建議

> 聯準會最近的利率決策和科技大廠的 AI 支出，跟我持有的台積電和 0050 有什麼關係？如果你建議調整配置，請說明理由，也列出建議的比例。

1. **看回答怎麼解讀持股。** 利率決策和 AI 支出，分別跟這兩個標的有什麼關係？
2. **打開一則引用。** 對照回答和原文，確認這個說法有沒有根據、事件發生在哪一天。
3. **看提案會改什麼。** 對照原本設定的比例和 AI 建議的比例，再選擇套用或拒絕。

<code class="shortcut">uv run chat-bridge</code>
