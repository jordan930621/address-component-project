# 地址組件實作專案（S06）

本專案依據《地址組件實作規格》實作，採用 **HTML5 + 外部 CSS3 + 原生 JavaScript** 前端組件，搭配 **Python 3.12 + FastAPI** 後端服務，並透過 **Pytest** 與 **Playwright（Python 版）** 完成第 8 節全部 21 項 QA 驗收案例。

## 1. 環境需求

- **作業系統**：Ubuntu Linux / Windows
- **Python 版本**：Python 3.12+
- **套件管理工具**：`uv`
- **瀏覽器測試依賴**：Playwright Chromium

## 2. 安裝與啟動方式

### 安裝依賴套件
uv sync
uv run playwright install chromium
啟動應用程式
uv run uvicorn main:app --host 0.0.0.0 --port 8000
示範網頁網址：http://127.0.0.1:8000/

地址資料 API 端點：http://127.0.0.1:8000/api/address-data

Swagger API 文件：http://127.0.0.1:8000/docs

停用服務方式：在執行伺服器的終端機視窗按下 Ctrl + C 即可正常關閉。
## 3. 執行自動化測試
請確認 8000 連接埠未被其他服務佔用後，於專案根目錄執行：

# 執行全部測試（包含 API 契約測試與 21 項 Playwright E2E 測試）
uv run pytest -v

# 僅執行後端 API 單元／契約測試
uv run pytest tests/test_api.py -v

# 僅執行前端瀏覽器 E2E 測試
uv run pytest tests/test_e2e.py -v
測試結果統計
通過（Passed）：23 項（API 契約測試 2 項 + 第 8 節 QA 案例 21 項）
失敗（Failed）：0 項
未執行（Skipped / Not Run）：0 項