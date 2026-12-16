# 地址組件實作專案（S06）

依《地址組件實作規格》實作的地址選擇器：郵遞區號、縣市、行政區三欄連動。
前端為 HTML5／CSS3／原生 JavaScript，後端為 Python＋FastAPI，測試使用 Pytest 與 Playwright（Python 版）。

## 環境需求

- Python 3.12 以上
- [uv](https://docs.astral.sh/uv/)
- E2E 測試需要瀏覽器：系統已安裝的 Microsoft Edge，或 Playwright 的 Chromium

## 啟動

```powershell
uv sync
```

```powershell
uv run uvicorn main:app --host 127.0.0.1 --port 8000
```

- 示範頁：<http://127.0.0.1:8000/>
- 地址資料 API：<http://127.0.0.1:8000/api/address-data>
- 停用：在執行伺服器的終端機按 `Ctrl + C`

若 8000 埠已被占用（例如 VS Code 的連接埠轉送），把 `--port` 改成其他數字，例如 `8010`，網址也跟著改。

## 測試

測試會自行挑選空閒連接埠並啟動伺服器，不必先手動啟動。

使用系統的 Microsoft Edge（不需另外下載瀏覽器）：

```powershell
uv run pytest -v --browser-channel msedge
```

或使用 Playwright 的 Chromium（第一次需先下載）：

```powershell
uv run playwright install chromium
```

```powershell
uv run pytest -v
```

只測 API：

```powershell
uv run pytest tests/test_api.py -v
```

測試結果見 [docs/acceptance.md](docs/acceptance.md)。

## 檔案

| 檔案 | 內容 |
| --- | --- |
| `main.py` | `GET /api/address-data` 與靜態檔案 |
| `static/address-picker.js` | 可重複使用的地址組件，不呼叫 API |
| `static/demo.js` | 示範頁：載入資料、共用狀態、兩個表單、重試與重設 |
| `tests/test_api.py` | API 契約測試 |
| `tests/test_e2e.py` | 規格第 8 節 21 項案例與組件契約測試 |

## 使用組件

```js
const picker = new AddressPicker(container, {
  records,                                        // 必要，尚未載入時為 []
  value: { zipCode: "", city: "", district: "" }, // 必要
  status: "ready",                                // 必要：idle／loading／ready／error
  error: null,                                    // 以下可省略
  disabled: false,
  readonly: false,
  required: false,
  onChange: (value) => {},                        // change 事件：完整三欄
  onRetry: () => {},                              // retry 事件：不帶資料
});

picker.setProps({ records, status: "ready" });                      // 更新任一 props
picker.setProps({ value: { zipCode: "", city: "", district: "" } }); // 重設，不會觸發 change
```

初始地址只在資料首次就緒時驗證一次。規格未定義就緒後父頁面再傳入不一致地址的行為，組件會照收，由父頁面負責。

## 完成與未完成

已完成：規格第 1 節「包含的功能」全部項目。

與規格不同或未做：

- **技術棧**：規格第 9 節欄位寫 Vue 3＋TypeScript／Node.js，補充說明則寫原生 JavaScript＋FastAPI。本專案依補充說明實作，因此沒有 `npm ci`、`npm run dev` 等指令，以上方的 `uv` 指令取代，也沒有 TypeScript 型別檢查與前端建置步驟。
- **必填驗證**：組件只標示必填；依規格由頁面在送出時驗證，而示範頁不含送出功能（規格第 1 節排除）。
