# TQC Python 練習站

以 Flask 提供 TQC Python 3 分類題庫、網頁程式編輯、自訂輸入執行與自動批改。第一版涵蓋九類共 90 題。

## 啟動

需要 Python 3.12。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

開啟 http://127.0.0.1:5000 。瀏覽題庫後選擇題目，在編輯器中作答，輸入測試資料並執行或提交。

## MVC 與 API

- `app/models/` 讀取題庫索引與指定題目，並保存補充測試資料。
- `app/controllers/` 處理 Flask 路由、請求驗證與 JSON 回應。
- `app/templates/`、`app/static/` 提供深色介面及前端互動。
- `app/services/` 負責隔離執行與輸出比對。

首頁透過 `GET /api/problems` 取得題號、題名與分類等索引。選題後由 `GET /api/problems/<id>` 取得該題說明、公開範例及起始程式。隱藏案例不會傳至瀏覽器。

前端以 JSON 將程式碼與自訂輸入傳給 `POST /api/problems/<id>/run`。批改使用 `POST /api/problems/<id>/judge`。後端透過本機 Python subprocess 執行後回傳結果。

## 題庫與批改

- `data/類別/題號/` 中的數字檔名 Python 檔提供題目說明，`PYD*.py` 提供起始程式，`.txt` 與 `.dat` 提供檔案題的初始資料。
- 網頁直接顯示原始題目中的範例文字，保留交錯輸入輸出的排列。
- 每題目錄統一使用 `tests.json`，以 `cases` 和 `hidden_cases` 提供批改資料。缺少 `cases` 時無法提交批改。
- 批改預設只比較標準輸出，保留空白字元，容許最後一個換行的差異。若要比對案例中指定的輸出檔案，將 `app/config.py` 的 `CHECK_OUTPUT_FILES` 設為 `True`。
- 僅要求寫入檔案且沒有標準輸出的題目，在關閉檔案檢查時無法驗證檔案是否正確寫入。
- 多數題目目前只有公開範例測試，通過表示通過現有案例。正式使用前應逐題補充邊界與隱藏測試。
- 第九類每次執行皆使用全新的容器工作目錄，初始檔案會重新建立。

## 執行隔離

每次執行建立獨立暫存目錄，預設逾時 3 秒，限制標準輸出與錯誤輸出各 64 KiB。執行結束後清除暫存目錄。subprocess 無法隔離主機檔案、網路或記憶體，請僅在本機執行可信任程式，勿公開此服務。

目前服務預設僅監聽本機。公開部署前仍需加入請求頻率限制、併發控制、獨立評測服務與安全審查。

## 測試

```powershell
python -m unittest discover -s tests -v
```

網站單元測試使用模擬執行器。

## 範圍

本版提供首頁、分類題庫、題目詳情、編輯器、執行及批改。會員、歷史紀錄、錯題重練與模擬考留待後續版本。
