# TQC Python 練習站

題庫資料來源：[TQC_python](https://github.com/telunyang/TQC_python)。

以 Flask 製作的 TQC Python 練習網站，提供九大題型共 90 題、網頁程式編輯、自訂輸入與自動批改。

## 套件列表

- Flask 3.1.3
- Python 3.12（內建 subprocess、tempfile 等標準函式庫）

Flask 的安裝版本可透過 `python -m pip show Flask` 或 `python -m pip list` 查看。

## 成果

- 深色解題工作區，支援分類展開、題目搜尋及上一題／下一題導覽。
- 左側顯示題目說明與範例，右側提供 Python 編輯器。
- 支援自訂輸入、執行程式與提交批改。
- 批改結果以中文提示通過或失敗。

### 展示影片

<!-- 影片上傳後，將下方網址換成實際連結並移除註解。
[觀看展示影片](影片網址)
-->

## 使用方法

在專案根目錄開啟 PowerShell，執行

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

開啟 http://127.0.0.1:5000 ，選擇題目後在右側撰寫程式。若要自行測試，在「自訂輸入」填入資料，每次 `input()` 對應一行，再按「執行程式」。按「提交批改」會使用系統測試案例。

## 專案結構

- `app/models/` 讀取題庫與題目資料。
- `app/controllers/` 處理 Flask 路由與 API。
- `app/templates/`、`app/static/` 提供網頁與互動樣式。
- `app/services/` 負責程式執行與輸出比對。
- `data/` 存放題目、起始程式、測試資料與檔案題素材。
- `tests/` 存放網站單元測試。

## 批改與執行

每題的 `tests.json` 保存測試案例。預設比較標準輸出，保留格式化空白。若需比對指定輸出檔案，可將 `app/config.py` 中的 `CHECK_OUTPUT_FILES` 設為 `True`。僅寫入檔案且沒有標準輸出的題目，關閉檔案檢查時無法驗證寫入結果。

程式使用本機 Python subprocess 執行，每次建立暫存目錄，預設逾時 3 秒。此方式無法隔離主機檔案、網路與記憶體，請僅在本機執行可信任的程式碼，勿公開服務。

## 網站測試

```powershell
python -m unittest discover -s tests -v
```
