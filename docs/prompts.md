# 使用的 Prompt

專案分兩輪完成，日期皆為 2026-12-16。

| 輪次 | 提交 | AI 工具 | 本文件收錄 |
| --- | --- | --- | --- |
| 第一輪：初版實作 | `ebbc39c`（14:15） | Google Gemini（網頁版） | 學員提供的操作與指令摘要，非逐字 Prompt |
| 第二輪：複驗與修正 | `886966b` | Claude Code／Claude Opus 5.5 | 由對話紀錄擷取的 Prompt 原文 |

## 第一輪：操作與指令摘要

1. **技術棧轉換**：將原始規格（Vue 3 + TypeScript + Node.js）對照轉換為個人慣用技術棧（HTML5 + 外部 CSS3 + 原生 JavaScript + Python FastAPI，以 `uv` 管理虛擬環境，並使用 `pytest` 與 Python 版 `Playwright` 進行自動化測試）。
2. **規格書與環境建置**：貼入完整《地址組件實作規格》（S06），確認透過 VS Code Remote-SSH 連線至 Ubuntu 虛擬機建立專案目錄 `~/address-component-project` 與 `uv` 環境。
3. **前後端程式碼實作**：依序生成 `main.py`（`GET /api/address-data` 與同源靜態掛載）、`static/index.html`、`static/style.css` 與 `static/address-picker.js`。
4. **自動化測試與除錯**：貼入第 8 節 21 項 QA 驗收表格，生成 `tests/test_api.py` 與 `tests/test_e2e.py`。首輪執行 23 項測試通過 22 項，發現案例 3 重試失敗（`.load-error-box` 的 `display: flex` 覆蓋 `.hidden`），於 `static/style.css` 加上 `display: none !important;` 後複驗 23 項全數通過，並推送至 GitHub。

## 第二輪：後續 Prompt

首則 Prompt 為文末的規格全文，之後依序為：

2. 維持現狀
3. 提交
4. 推送並開 PR
5. 已登入，繼續
6. 幫我整理一份用於其他ai工具更新進度的提示詞
7. 合併 PR
8. 更新本機
9. 更新交接提示詞
10. 補填完整 Prompt

## 第二輪：首則 Prompt（規格全文）

~~~~markdown
# 地址組件實作規格

作者與版本：S06

> 本文件由學員填寫。填寫完成不代表內容已通過語意或可行性審查。

## 1. 這次要做出什麼？

### 使用情境

填寫會員地址的使用者，可輸入郵遞區號或選擇縣市與行政區，讓三個欄位始終一致。

### 預期結果

輸入 244 得到新北市／林口區；改選臺北市時清空郵遞區號與行政區；再選松山區得到 105。錯誤與查無資料時不得保留矛盾的舊地址。

### 這次包含的功能

- 三個核心欄位連動情境
- 一次取得題目六筆資料的真實地址 API
- 載入、失敗重試、輸入格式與查無資料提示
- 可重複使用的地址組件與兩個獨立表單示範
- 操作案例、自動化測試與啟動說明

### 這次不包含的功能

- 完整全臺郵遞區號資料、道路門牌
- 登入、資料庫、會員資料送出等業務功能

### 補充說明

六筆資料為題目教學資料，三碼為本題範圍。本次先完成規格 MD；程式及測試為後續 AI 實作的交付內容。

## 2. 前端要跟後端拿什麼資料？

### 你決定用幾隻 API？

只用 1 隻

### 為什麼這樣選？

原本四隻分別取得縣市、依縣市取得行政區、以郵遞區號查地址、以縣市與行政區查郵遞區號。六筆資料小且少變動，可合為一隻整批 API；前端負責查詢與連動。同一網頁應用首次開啟載入一次，應用內切換頁面與三個核心操作各零次請求；重新整理或手動重試才增加請求。代價是資料更新需重新載入，資料量大時應重新評估。

### API 卡片

#### API 1：一次取得六筆地址資料

GET /api/address-data

輸入參數（GET 為 query；其餘依約定）：

```json
{}
```

下行 Response：

```json
{
  "version": "sample-v1",
  "records": [
    {
      "zipCode": "244",
      "city": "新北市",
      "district": "林口區"
    },
    {
      "zipCode": "220",
      "city": "新北市",
      "district": "板橋區"
    },
    {
      "zipCode": "241",
      "city": "新北市",
      "district": "三重區"
    },
    {
      "zipCode": "105",
      "city": "臺北市",
      "district": "松山區"
    },
    {
      "zipCode": "110",
      "city": "臺北市",
      "district": "信義區"
    },
    {
      "zipCode": "106",
      "city": "臺北市",
      "district": "大安區"
    }
  ]
}
```

### 補充說明

無 query、無 body，不需要登入；request 的 {} 代表沒有參數，不代表 GET 要傳送 body。version 為非空字串；records 為題目六筆地址的陣列，每筆 zipCode 為三個半形數字的字串，city 與 district 為非空字串。zipCode 及 city＋district 必須各自唯一。資料載入失敗、空陣列或格式錯誤統一顯示「地址資料載入失敗，請重試」，不使用無效資料。本題不要求填寫 HTTP 狀態碼。

## 3. 畫面裡的資料要怎麼放？

### A. 地址清單

```json
[
  {
    "zipCode": "244",
    "city": "新北市",
    "district": "林口區"
  },
  {
    "zipCode": "220",
    "city": "新北市",
    "district": "板橋區"
  },
  {
    "zipCode": "241",
    "city": "新北市",
    "district": "三重區"
  },
  {
    "zipCode": "105",
    "city": "臺北市",
    "district": "松山區"
  },
  {
    "zipCode": "110",
    "city": "臺北市",
    "district": "信義區"
  },
  {
    "zipCode": "106",
    "city": "臺北市",
    "district": "大安區"
  }
]
```

### B. 目前選到的地址

```json
{
  "zipCode": "",
  "city": "",
  "district": ""
}
```

### C. 載入中的狀態

```json
{
  "status": "ready",
  "error": null,
  "version": "sample-v1"
}
```

### 每個欄位是做什麼的

| 欄位 | 用途（用一句話說明） |
| --- | --- |
| records | A 區的地址陣列，取自 API response.records；初始 []，載入成功後保存六筆，同一網頁應用內共用 |
| records[].zipCode | 每筆地址的郵遞區號，三碼字串，例如 "244" |
| records[].city | 每筆地址的縣市名稱，例如 "新北市" |
| records[].district | 每筆地址的行政區名稱，例如 "林口區" |
| value | B 區的目前選取值，由前端保存；每個表單各自一份，並作為第四頁的 value 傳入地址組件 |
| value.zipCode | 使用者目前輸入的字串，可暫存 24、ABC、999 等未通過驗證的輸入；有效時為三碼，初始與清空時為 "" |
| value.city | 目前選到的縣市，字串；初始與清空時為 "" |
| value.district | 目前選到的行政區，字串；初始或改縣市後為 "" |
| loadState | C 區的資料載入狀態；同一網頁應用內共用，與各表單的輸入錯誤分開管理 |
| loadState.status | C 區的載入狀態，由前端管理：idle 未開始、loading 載入中、ready 可使用、error 載入失敗 |
| loadState.error | 前端保存的載入失敗訊息，型別為 string 或 null；初始與載入成功時為 null，不是 API response 的欄位 |
| loadState.version | 取自 API response.version，型別為 string 或 null；未載入時為 null，載入成功後為 "sample-v1" |

### 補充說明

這頁是前端資料模型，不是完整 API response。三區展示同一時點：資料已載入成功，使用者尚未選地址。尚未載入時，records 為 []，loadState 為 { status: "idle", error: null, version: null }。B 區物件在程式中命名為 value，C 區物件命名為 loadState。收到第二頁回傳後，records = response.records、loadState.version = response.version、loadState.status = "ready"、loadState.error = null。status、error 與 value 由前端管理，不要求後端回傳。cities 由 records 的 city 去重取得；districts 依 value.city 篩選 records 後取得，未選縣市時為 []；它們是衍生選項，不是 API 原始欄位。六筆資料用 Array.find 查詢即可。共用 records 與 loadState，各表單的 value 和輸入錯誤訊息分開保存；第四頁傳入的 status、error 分別取自 loadState.status、loadState.error。

## 4. 地址組件要接收什麼、回傳什麼？

### 頁面傳進來的資料

| 欄位名稱 | 一定要給嗎？ | 這個欄位是做什麼的？ |
| --- | --- | --- |
| records | 一定要給 | 唯讀地址清單，尚未載入時為 [] |
| value | 一定要給 | 父頁面持有的完整地址物件；初始三欄為空字串 |
| status | 一定要給 | 資料載入狀態 idle／loading／ready／error |
| error | 可以不給 | 載入錯誤訊息，預設 null |
| disabled | 可以不給 | 布林值，預設 false；為 true 時不接受使用者修改 |
| readonly | 可以不給 | 布林值，預設 false；為 true 時只能檢視，不接受使用者修改 |
| required | 可以不給 | 布林值，預設 false；標示必填，表單提交驗證由頁面處理 |

### 回傳事件名稱

change

### 什麼時候回傳？

使用者操作導致地址值改變時，一次回傳整組新值，包含不完整輸入、格式錯誤與查無資料；無效初始值被清空時通知一次。三欄值未變不發送，父頁面重設也不回送 change。

### 選完後回傳的資料

```json
{
  "zipCode": "244",
  "city": "新北市",
  "district": "林口區"
}
```

### 頁面負責

取得地址資料、保存各表單選取值、處理重試與重設、驗證及送出整份表單。

### 地址選擇器負責

處理三欄連動、顯示提示、回傳完整選取值；不修改傳入的資料，不直接送出整份表單。

### 補充說明

各部分要做什麼：頁面管資料與表單；地址組件管欄位連動；後端提供六筆地址資料。value 永遠包含 zipCode、city、district 三個字串，payload 展示成功範例；錯誤時仍回傳整組目前值，例如 {"zipCode":"999","city":"","district":""}。status、error 分別取自第三頁 loadState.status、loadState.error；輸入錯誤由各組件獨立保存。status 非 ready 或 disabled／readonly 為 true 時禁止使用者操作三欄。重試另發 retry 事件（不帶資料），由頁面呼叫 API；載入中重複操作不新增請求。系統回填整組值，不再觸發使用者改縣市的清空流程。父頁面重設為三欄空字串時清除輸入錯誤，不回送 change。

## 5. 使用者操作後，畫面怎麼變？

### 操作表

| 操作前 | 做了什麼 | 操作後 |
| --- | --- | --- |
| 頁面剛開啟，地址資料尚未準備好 | 載入題目六筆地址資料 | 載入中停用三欄；成功後保存 records、version，status 設 ready，驗證初始值；disabled／readonly 仍不可編輯 |
| 正在載入地址資料 | 連線失敗、空資料或資料格式不正確 | 顯示「地址資料載入失敗，請重試」，停用三欄，不使用無效資料 |
| 地址資料載入失敗 | 按重試 | 清除載入錯誤、status 改 loading，共用進行中的請求；成功後可操作（disabled／readonly 除外），失敗仍可重試 |
| 資料已載入，三欄空白 | 輸入 244 | 查本機 records，帶入 244／新北市／林口區；行政區選項改為新北市各區 |
| 244／新北市／林口區 | 改選臺北市 | 變成空白／臺北市／空白；行政區選項改為松山區、信義區、大安區 |
| 空白／臺北市／空白 | 選擇松山區 | 查本機 records，帶入 105／臺北市／松山區 |
| 已有地址或正在輸入 | 清空郵遞區號 | 三欄清空、行政區選項清空、清除欄位訊息 |
| 已有有效地址 | 郵遞區號改為 24（1～2 個半形數字） | 保留 24，清空縣市／行政區，等待輸入完成，不顯示錯誤 |
| 資料已載入 | 輸入 ABC、全形 ２４４ 或超過三碼 | 保留輸入、清空縣市／行政區，提示「請輸入三個半形數字」 |
| 資料已載入 | 輸入 999，records 查不到 | 保留 999、清空縣市／行政區，提示「查無對應地址」 |
| 244／新北市／林口區 | 重選相同的新北市 | 三欄保持原值，不清空、不重複通知父頁面 |
| 已有有效地址 | 清空縣市 | 三欄清空、行政區選項清空、清除欄位訊息 |
| 105／臺北市／松山區 | 清空行政區 | 保留臺北市、清空郵遞區號與行政區、清除欄位訊息 |
| 資料載入成功，父頁面有初始地址 | 檢查初始值是否全空或與同一筆 records 一致 | 有效則保留；無效則清空三欄並提示「初始地址無效」 |
| 已有縣市，但行政區與該縣市不匹配 | 收到無效行政區選擇 | 保留縣市、清空郵遞區號與行政區，提示「請重新選擇行政區」 |

### 流程圖

```mermaid
flowchart TD
  ref_load_start["頁面開啟"]
  ref_load_fetch["載入六筆地址資料 停用三欄、顯示載入中"]
  ref_load_valid{"請求成功且資料有效？ 非空、欄位正確、鍵值唯一"}
  ref_load_error["顯示載入失敗與重試 停用三欄，不使用無效資料"]
  ref_load_retry["使用者按重試 清除錯誤，重新載入"]
  ref_load_save["保存 records、version status = ready、error = null"]
  ref_load_initial{"初始值全空或與 同一筆資料一致？"}
  ref_load_clear["清空三欄，通知父頁面 提示「初始地址無效」"]
  ref_load_ready["啟用欄位，等待操作 disabled／readonly 仍不可編輯"]
  ref_zip_input["資料就緒且可編輯 使用者輸入郵遞區號"]
  ref_zip_partial{"空白或 1～2 個 半形數字？"}
  ref_zip_wait["保留輸入，清空縣市／行政區 清除訊息；值改變則通知一次"]
  ref_zip_format{"恰為三個半形數字？"}
  ref_zip_invalid["保留輸入，清空縣市／行政區 提示「請輸入三個半形數字」 值改變則通知一次"]
  ref_zip_lookup["以 zipCode 查本機 records 不再呼叫 API"]
  ref_zip_found{"找到對應資料？"}
  ref_zip_missing["保留輸入，清空縣市／行政區 提示「查無對應地址」 值改變則通知一次"]
  ref_zip_fill["一次回填三欄、清除訊息 244 → 新北市／林口區"]
  ref_zip_end["更新行政區選項、通知父頁面 系統回填不觸發改縣市清空"]
  ref_city_input["資料就緒且可編輯 使用者選擇或清空縣市"]
  ref_city_same{"與目前縣市相同？"}
  ref_city_keep["保留三欄原值 不重複通知父頁面"]
  ref_city_empty{"新縣市為空白？"}
  ref_city_clear["三欄、行政區選項及訊息清空 一次通知父頁面"]
  ref_city_change["保留新縣市 清空郵遞區號、行政區及訊息"]
  ref_city_options["依新縣市篩選行政區 臺北市：松山／信義／大安"]
  ref_city_end["一次通知父頁面 空白／臺北市／空白"]
  ref_district_input["資料就緒、可編輯且已選縣市 使用者選擇或清空行政區"]
  ref_district_empty{"行政區為空白？"}
  ref_district_clear["保留縣市，清空郵遞區號 清除訊息，一次通知父頁面"]
  ref_district_lookup["以 city＋district 查本機 records，不再呼叫 API"]
  ref_district_found{"找到對應資料？"}
  ref_district_invalid["保留縣市，清空郵遞區號／行政區 提示「請重新選擇行政區」 值改變則通知一次"]
  ref_district_fill["一次回填三欄、清除訊息 臺北市＋松山區 → 105"]
  ref_district_end["一次通知父頁面 105／臺北市／松山區"]
  ref_load_start --> ref_load_fetch
  ref_load_fetch --> ref_load_valid
  ref_load_valid -->|"否"| ref_load_error
  ref_load_error -->|"按重試"| ref_load_retry
  ref_load_retry --> ref_load_fetch
  ref_load_valid -->|"是"| ref_load_save
  ref_load_save --> ref_load_initial
  ref_load_initial -->|"是"| ref_load_ready
  ref_load_initial -->|"否"| ref_load_clear
  ref_load_clear --> ref_load_ready
  ref_zip_input --> ref_zip_partial
  ref_zip_partial -->|"是"| ref_zip_wait
  ref_zip_partial -->|"否"| ref_zip_format
  ref_zip_format -->|"否"| ref_zip_invalid
  ref_zip_format -->|"是"| ref_zip_lookup
  ref_zip_lookup --> ref_zip_found
  ref_zip_found -->|"否，例如 999"| ref_zip_missing
  ref_zip_found -->|"是，例如 244"| ref_zip_fill
  ref_zip_fill --> ref_zip_end
  ref_city_input --> ref_city_same
  ref_city_same -->|"是"| ref_city_keep
  ref_city_same -->|"否"| ref_city_empty
  ref_city_empty -->|"是"| ref_city_clear
  ref_city_empty -->|"否"| ref_city_change
  ref_city_change --> ref_city_options
  ref_city_options --> ref_city_end
  ref_district_input --> ref_district_empty
  ref_district_empty -->|"是"| ref_district_clear
  ref_district_empty -->|"否"| ref_district_lookup
  ref_district_lookup --> ref_district_found
  ref_district_found -->|"否"| ref_district_invalid
  ref_district_found -->|"是"| ref_district_fill
  ref_district_fill --> ref_district_end
```

### 補充說明

完整參考解答：採用「頁面開啟時，一次載入題目六筆地址資料」方案。
本題使用三碼郵遞區號；三個核心情境為輸入 244、改選臺北市、選松山區。資料準備好後，欄位操作都在前端完成，不再發出查詢請求。
延伸規則：不完整輸入先清空舊縣市／行政區並等待；格式錯誤與查無資料保留輸入、清空舊地址並提示。載入失敗時停用欄位，按重試才重新載入。這些是本參考版本採用的明確決定。
回填時一次更新整組 zipCode／city／district；系統回填不再觸發「使用者改縣市」的清空流程。凡使用者操作改變三欄值（含不完整輸入、格式錯誤、查無資料與清空），都只發送一次 change，帶有完整目前值；值未變則不發送。多個表單共用唯讀地址資料、載入狀態與進行中的請求，不共用選取值及輸入錯誤。
載入成功後檢查父頁面初始值：三欄全空或對應同一筆 records 才接受，否則清空三欄並通知一次，提示初始地址無效。父頁面重設時清空欄位訊息且不回送 change；status 非 ready 或 disabled／readonly 時不接受使用者操作。必填驗證由父頁面送出表單時處理。
流程分成「資料載入」「輸入郵遞區號」「切換縣市」「選擇行政區」四段，各段結束後等待下一次使用者操作。請讓第 2、3、4、6、7、8 項的契約、資料及測案與本方案一致。

## 6. 輸入不對或資料拿不到時，怎麼處理？

### 出錯情境

| 什麼情況？ | 使用者會看到的提示 | 欄位要不要清空？ | 接下來使用者能做什麼？ |
| --- | --- | --- | --- |
| 清空郵遞區號 | 不顯示錯誤，清除舊訊息 | 三欄全部清空 | 等待輸入 |
| 輸入 24（1～2 個半形數字） | 不顯示錯誤，等待輸入完成 | 清空縣市與行政區 | 等待輸入 |
| ABC、全形 ２４４ 或超過三碼 | 請輸入三個半形數字 | 清空縣市與行政區 | 直接改正重新輸入 |
| 999 等格式正確但查無資料 | 查無對應地址 | 清空縣市與行政區 | 改用下拉選單 |
| 載入失敗、空資料或資料格式錯誤 | 地址資料載入失敗，請重試 | 停用欄位 | 按「重試」 |
| 載入成功後發現初始三欄不一致 | 初始地址無效 | 三欄全部清空 | 直接改正重新輸入 |

### 補充說明

不完整、格式錯誤與查無資料都保留使用者目前輸入的郵遞區號，清除舊 city／district。無效行政區則保留 city、清空 zipCode／district，提示「請重新選擇行政區」。錯誤解除後清除相應訊息；使用者輸入驗證不新增 API 請求。

## 7. 資料什麼時候載入或更新？

### 什麼時候第一次拿資料？

頁面一打開就載入

### 補充原因

六筆教學資料一次載入後，三個核心操作都在前端查詢，不必等待後端。

### 不同頁面要不要共用同一份資料？

共用：拿一次，所有頁面一起用

### 拿資料失敗時怎麼辦？

顯示提示和「重試」按鈕

### 什麼時候要重新拿一次？

使用者重新整理頁面時

### 共用資料的補充原因

同一網頁應用內的頁面與組件共用 records、loadState 及進行中的請求；各表單的 value 與輸入錯誤獨立。重新整理或另開瀏覽器分頁，會建立新的應用並重新載入。

### 補充說明

首次需要地址資料時依「頁面一打開」載入；同一應用內切換頁面若已有有效資料則沿用。idle → loading → ready 或 error；重試時 error → loading，清空載入錯誤，成功後保存 records、version 並驗證初始地址，失敗仍可重試。載入中共用同一個請求，避免多組件或連按重試重複呼叫；失敗不永久快取。重新整理頁面時重拿；version 只記錄收到的版本，本題不輪詢或主動偵測版本更新。

## 8. 怎麼確認功能做對了？

### 測試案例

| 測試項目 | 操作前的狀態 | 操作步驟 | 預期結果 |
| --- | --- | --- | --- |
| 案例 1：載入題目六筆地址資料 | 頁面剛開啟，地址資料尚未準備好 | 載入題目六筆地址資料 | 載入中停用三欄；成功後保存 records、version，status 設 ready，驗證初始值；disabled／readonly 仍不可編輯 |
| 案例 2：連線失敗、空資料或資料格式不正確 | 正在載入地址資料 | 連線失敗、空資料或資料格式不正確 | 顯示「地址資料載入失敗，請重試」，停用三欄，不使用無效資料 |
| 案例 3：按重試 | 地址資料載入失敗 | 按重試 | 清除載入錯誤、status 改 loading，共用進行中的請求；成功後可操作（disabled／readonly 除外），失敗仍可重試 |
| 案例 4：輸入 244 | 資料已載入，三欄空白 | 輸入 244 | 查本機 records，帶入 244／新北市／林口區；行政區選項改為新北市各區 |
| 案例 5：改選臺北市 | 244／新北市／林口區 | 改選臺北市 | 變成空白／臺北市／空白；行政區選項改為松山區、信義區、大安區 |
| 案例 6：選擇松山區 | 空白／臺北市／空白 | 選擇松山區 | 查本機 records，帶入 105／臺北市／松山區 |
| 案例 7：清空郵遞區號 | 已有地址或正在輸入 | 清空郵遞區號 | 三欄清空、行政區選項清空、清除欄位訊息 |
| 案例 8：郵遞區號改為 24（1～2 個半形數字） | 已有有效地址 | 郵遞區號改為 24（1～2 個半形數字） | 保留 24，清空縣市／行政區，等待輸入完成，不顯示錯誤 |
| 案例 9：輸入 ABC、全形 ２４４ 或超過三碼 | 資料已載入 | 輸入 ABC、全形 ２４４ 或超過三碼 | 保留輸入、清空縣市／行政區，提示「請輸入三個半形數字」 |
| 案例 10：輸入 999，records 查不到 | 資料已載入 | 輸入 999，records 查不到 | 保留 999、清空縣市／行政區，提示「查無對應地址」 |
| 案例 11：重選相同的新北市 | 244／新北市／林口區 | 重選相同的新北市 | 三欄保持原值，不清空、不重複通知父頁面 |
| 案例 12：清空縣市 | 已有有效地址 | 清空縣市 | 三欄清空、行政區選項清空、清除欄位訊息 |
| 案例 13：清空行政區 | 105／臺北市／松山區 | 清空行政區 | 保留臺北市、清空郵遞區號與行政區、清除欄位訊息 |
| 案例 14：檢查初始值是否全空或與同一筆 records 一致 | 資料載入成功，父頁面有初始地址 | 檢查初始值是否全空或與同一筆 records 一致 | 有效則保留；無效則清空三欄並提示「初始地址無效」 |
| 案例 15：收到無效行政區選擇 | 已有縣市，但行政區與該縣市不匹配 | 收到無效行政區選擇 | 保留縣市、清空郵遞區號與行政區，提示「請重新選擇行政區」 |
| 兩個表單互不影響 | 同頁有 A、B 兩組地址選擇器 | A 輸入 244，B 選臺北市／松山區 | A 保留 244／新北市／林口區；B 為 105／臺北市／松山區；資料只載入一次 |
| 系統回填不反向清空 | 資料 ready，三欄空白 | 輸入 244，記錄 change 事件 | 完整新狀態只通知一次；回填 city 後 zipCode 與 district 不會被清空 |
| 停用與唯讀 | 設定 disabled=true 或 readonly=true | 嘗試輸入或變更選單 | 三欄不可修改、不發送 change 事件 |
| 父頁面重設 | 先輸入 999，三欄為 999／空白／空白，顯示「查無對應地址」 | 父頁面將 value 設成三欄空字串 | 畫面三欄與輸入錯誤訊息清空，不發送 change |
| 錯誤與不完整輸入也通知父頁面 | 資料 ready，三欄原為 244／新北市／林口區 | 依序將輸入值換成 24、ABC、999，記錄每次輸入事件後的 change | 每次值改變各通知一次完整三欄；保留當次輸入，city／district 均為空字串。24 無錯誤；ABC 提示「請輸入三個半形數字」；999 提示「查無對應地址」 |
| 共用請求、重試與重新整理 | 新開應用有兩組地址選擇器，第一次載入失敗 | 按重試，載入中再次按重試；成功後切換應用內頁面，再重新整理瀏覽器 | 初次共用 1 次請求；重試只新增 1 次，載入中不重複；成功後應用內切頁不新增；重新整理再新增 1 次 |

### 補充說明

實際操作或自動化執行後，才在第三階段標記成功／失敗；未執行保持未測。核對新開頁面無快取時初始化一次請求，正常欄位操作不新增請求；每次手動重試新增一次。

## 9. 要用什麼做，最後要交什麼？

### 前端

Vue 3＋TypeScript

### 後端

Node.js

### 要在哪裡做？

建立新專案

### 做完要交什麼？

後端提供地址資料的程式
地址選擇器組件
一個使用組件的示範頁
照第 8 項寫的測試程式
啟動說明（README）
做了哪些、沒做哪些的回報

### 怎麼把它跑起來？

約定專案根目錄提供：
npm ci（安裝鎖定相依套件）
npm run dev（同時啟動前端與 Node.js 後端）
npm run test（單元與組件測試）
npm run test:e2e（瀏覽器整合測試）
npm run build（型別檢查及正式建置）
README 列出實際網址、連接埠、環境需求及停用方式。

### 補充說明

建立 HTML5 / 外部 CSS3 / 原生 JavaScript ＋ Python（FastAPI） 專案（使用 uv 管理虛擬環境），提供真實 GET /api/address-data，使用題目六筆固定資料，不需要資料庫。前端透過 FastAPI 靜態檔案掛載（同源路徑）或 CORS 設定呼叫後端 API。示範頁放兩組地址選擇器。以 Pytest（搭配 FastAPI TestClient 或 httpx）與 Playwright（Python 版） 實作第 8 項案例，交付測試結果並區分通過／失敗／未執行。本次課堂先交規格 MD，以上是後續 AI 實作目標。

## 待確認事項

目前未列出；審查若發現缺漏，仍須先釐清。

## 題目提供的六筆教學資料

郵遞區號使用字串。本題簡化為一個郵遞區號對應一組縣市與行政區，不能推論為真實地址的通用規則。

| zipCode | city | district |
| --- | --- | --- |
| 244 | 新北市 | 林口區 |
| 220 | 新北市 | 板橋區 |
| 241 | 新北市 | 三重區 |
| 105 | 臺北市 | 松山區 |
| 110 | 臺北市 | 信義區 |
| 106 | 臺北市 | 大安區 |

## 實作後驗收紀錄（由學員補填）

| 案例／規格條目 | 首輪結果：通過／失敗／未測 | 證據 | 修正與複驗結果 |
| --- | --- | --- | --- |
| 待填 | 未測 | | |

保留所用 AI 工具／模型、日期、完整 Prompt、首輪程式輸出及後續修改差異。無法執行的項目標為未測。
~~~~
