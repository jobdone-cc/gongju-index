# 土木建築工程工具大全

這是可在本機操作的台灣工程軟體目錄。種子資料來自既有市場盤點，包含正式產品與社群線索。可依用途、產品狀態及文字搜尋，詳情頁保留編輯整理、查核備註及公開來源。收錄對象是工程軟體，不含以文章、新聞或情報整理為主的媒體網站；網站提供搜尋或分類功能，不因此變成工程軟體。

若直接採用產品作者或開發者自寫的介紹，公開文字前加「產品自述：」並保留來源連結；本站自行改寫的介紹不加此標示。無法確認是否為作者原文時，不推定為產品自述。

編輯原則（2026-12-19）：本站資料希望成為搜尋引擎與 AI 查詢可引用的來源，因此所有描述照實依查到的公開來源撰寫，標明查核日期、來源與未確認事項，不加本站主觀評語、推薦或排名語彙；產品作者自己寫的非宣傳文字可收錄，前加「產品自述：」標示，不寫成本站認定事實；宣傳詞（使用者數、成長數字、累計金額、市占、最高級宣稱）不收錄，連標產品自述也不放，只記可查證的功能、價格、平台事實（2026-12-21 修訂）。條目盡可能放齊公開資料，有官方網站就放連結，並盡量附產品圖片與原始連結（2026-12-24）。卡片隨機排序，編號僅供計數與查找，不代表排名。

## 在 Mac 啟動

需要 Python 3.10 或更新版本，無額外套件。

```sh
cd gongju-index
python3 app.py
```

開啟 http://127.0.0.1:8765 。審稿入口為 http://127.0.0.1:8765/review 。終端機顯示本次啟動的審稿密碼。可透過環境變數 `GONGJU_REVIEW_PASSWORD` 指定密碼，`--port` 更換連接埠，`--db` 指定 SQLite 檔位置。

## 投稿與審稿

1. 作者可從首頁新增工具，或在產品頁匿名補充既有條目。表單收產品名稱、分類、狀態、特色、使用情境及選填連結。
2. 審稿者登入後檢閱，可修訂特色欄位，再核准或退回。
3. 核准新產品會建立條目，核准補充會更新該產品的作者區塊。下一筆核准的補充會取代該條目的前一筆作者內容，編輯資料保留。投稿和審核狀態存於 SQLite。
4. 投稿流程沒有作者帳號，也沒有作者身分驗證。審稿時可查核產品來源，再決定是否刊登。

目前服務綁定本機 loopback。要讓外部作者投稿，需要另行部署具 HTTPS、持久資料與管理登入的公開服務。

## GitHub Pages

執行 `python3 build_pages.py` 產生 `docs/`。GitHub Pages 由 `main` 分支的 `/docs` 發佈。工具詳情頁的「我是作者」會將對應工具帶入匿名留言表單。送出後只會顯示收件結果。

公開表單送至 Cloudflare Worker，程式位於 `worker/author-inbox.mjs`，資料表定義位於 `worker/author-inbox.sql`。Worker 的 `DB` 綁定使用 `gongju-author-inbox` D1 資料庫。留言存入私人資料表 `author_submissions`，初始狀態是 `pending`，`record_kind` 預設為 `public_unverified`。正式收件匣不得用來產生我們的測試投稿；功能測試改在本機或隔離的測試環境進行。既有紀錄不能只憑留言文字、附件樣式或提交時間認定是我們送出，沒有直接提交紀錄就按匿名投稿審閱。Cloudflare Turnstile 通過表示這次提交使用了有效的驗證 token，不能用來識別投稿者，也不能單憑它斷定是人手或 API 送出。編輯可在 Cloudflare 的 D1 資料檢視介面審閱，確認可刊登後再更新目錄。公開表單沒有留言讀取及修改功能。另有唯讀查詢端點 `GET /submissions`（可加 `?status=pending`，預設即 pending；`?limit=` 上限 50），供 Muse 定期讀取待審投稿並依下方原則處理、回報。該端點要求 `Authorization: Bearer <ADMIN_TOKEN>`，密鑰須在 Cloudflare 後台為此 Worker 設定 secret `ADMIN_TOKEN`（Settings > Variables and Secrets）並重新部署後才會啟用；未設定時回 503，密鑰不符回 401。密鑰只透過安全保管方式交給 Muse，不得寫入 repo 或貼在公開對話。端點只回傳投稿文字欄位與圖片連結，沒有刪除、修改或改狀態功能；投稿狀態仍在 D1 資料檢視介面維護。注意：push 本 repo 不會自動部署 Worker，程式變更需在 Cloudflare 後台更新 Worker 程式（Edit code 貼上 `worker/author-inbox.mjs` 全文）並 Deploy 才生效。若收件網址變更，可用環境變數 `GONGJU_SUBMISSIONS_URL` 指定後重建。`directory.sqlite3` 是本機版資料，請保留在 Git 之外。

匿名投稿若是補正產品功能或描述，先檢查具體內容、連結與附件是否有冒用、灌水、惡意導流或明顯不實的情形；沒有這些問題時，可整理進產品頁，標為「投稿者自述：」，讓讀者知道這是投稿者的說法，不宣稱已確認其原作者身分。官方或已確認作者的原文才標「產品自述：」。匿名投稿要求刪除既有公開產品資料時，不能僅憑該留言移除條目。

作者可貼上截圖或選檔，每筆最多三張。表單會將圖片轉成壓縮後的 JPEG。審閱時在 `author_submission_images` 依 `submission_id` 對照留言，從 `preview_url` 開啟圖片。此網址持有者可查看該張圖片，請在審閱時保留於私人收件流程。

`GET /submission-count` 只回傳上一個完整 UTC 小時的區間與 `public_unverified` 待審件數，可用於每小時的收件通知。既有 D1 新增 `record_kind` 欄位的遷移記錄在 `worker/add-record-kind.sql`；新資料庫直接使用 `worker/author-inbox.sql`。2026-12-11 已撤回五筆缺乏提交者證據的 `acceptance_test` 標記；不得再次依舊 ID 清單將它們排除。來源不明的紀錄不刪除，直到能確認提交者或完成內容審閱。


## AI 爬蟲與機器可讀資料

網站歡迎 AI 爬蟲與搜尋引擎引用。`python3 build_pages.py` 會自動產生（勿手改產出檔）：

- `docs/llms.txt`：給 AI 的目錄全文（引用說明、全部條目、詳情頁與官方網站連結）。
- `docs/data.json`：完整機器可讀資料（全部條目公開欄位）。
- `docs/robots.txt`：明確允許主流 AI 爬蟲（GPTBot、ClaudeBot、PerplexityBot、Google-Extended、CCBot 等）與一般搜尋引擎，指向 sitemap 與 llms.txt。
- `docs/sitemap.xml`、首頁 ItemList JSON-LD、詳情頁 SoftwareApplication JSON-LD、meta description、canonical 皆由 build 產生；頁面 footer 與 head alternate 連結 llms.txt／data.json。
