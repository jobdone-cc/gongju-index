# 土木建築工程工具大全

這是可在本機操作的台灣工程軟體目錄。種子資料來自既有市場盤點，包含正式產品與社群線索。可依用途、產品狀態及文字搜尋，詳情頁保留編輯整理、查核備註及公開來源。

若直接採用產品作者或開發者自寫的介紹，公開文字前加「產品自述：」並保留來源連結；本站自行改寫的介紹不加此標示。無法確認是否為作者原文時，不推定為產品自述。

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

公開表單送至 Cloudflare Worker，程式位於 `worker/author-inbox.mjs`，資料表定義位於 `worker/author-inbox.sql`。Worker 的 `DB` 綁定使用 `gongju-author-inbox` D1 資料庫。留言存入私人資料表 `author_submissions`，初始狀態是 `pending`，`record_kind` 預設為 `public_unverified`。正式環境的功能驗收投稿須記下 ID，完成測試後明確標為 `acceptance_test`；每日收件檢查須按此欄位分開回報，不得從留言猜測投稿者身分。編輯可在 Cloudflare 的 D1 資料檢視介面審閱，確認可刊登後再更新目錄。公開表單沒有留言讀取及修改功能。若收件網址變更，可用環境變數 `GONGJU_SUBMISSIONS_URL` 指定後重建。`directory.sqlite3` 是本機版資料，請保留在 Git 之外。

作者可貼上截圖或選檔，每筆最多三張。表單會將圖片轉成壓縮後的 JPEG。審閱時在 `author_submission_images` 依 `submission_id` 對照留言，從 `preview_url` 開啟圖片。此網址持有者可查看該張圖片，請在審閱時保留於私人收件流程。

`GET /submission-count` 只回傳上一個完整 UTC 小時的區間與非測試待審件數，可用於每小時的收件通知。既有 D1 的測試分類遷移記錄在 `worker/mark-acceptance-tests.sql`；新資料庫直接使用 `worker/author-inbox.sql`。
