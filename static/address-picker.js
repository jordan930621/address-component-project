/**
 * 驗證 API 下行資料格式（符合規格第 2 節）
 * - version 為非空字串
 * - records 為非空陣列
 * - 每筆 zipCode 為三個半形數字字串，city 與 district 為非空字串
 * - zipCode 及 city+district 各自唯一
 */
function validateApiPayload(payload) {
  if (!payload || typeof payload !== "object") return false;
  if (typeof payload.version !== "string" || payload.version.trim() === "") return false;
  if (!Array.isArray(payload.records) || payload.records.length === 0) return false;

  const zipSet = new Set();
  const cityDistrictSet = new Set();
  const zipRegex = /^[0-9]{3}$/;

  for (const item of payload.records) {
    if (!item || typeof item !== "object") return false;
    if (typeof item.zipCode !== "string" || !zipRegex.test(item.zipCode)) return false;
    if (typeof item.city !== "string" || item.city.trim() === "") return false;
    if (typeof item.district !== "string" || item.district.trim() === "") return false;

    const pairKey = `${item.city}::${item.district}`;
    if (zipSet.has(item.zipCode) || cityDistrictSet.has(pairKey)) {
      return false;
    }
    zipSet.add(item.zipCode);
    cityDistrictSet.add(pairKey);
  }
  return true;
}

/**
 * 可重複使用的地址選擇器組件（規格第 4～6 節）
 */
class AddressPicker {
  constructor(container, options = {}) {
    this.container = container;
    this.records = Array.isArray(options.records) ? options.records : [];
    this.value = {
      zipCode: options.value?.zipCode ?? "",
      city: options.value?.city ?? "",
      district: options.value?.district ?? "",
    };
    this.status = options.status ?? "idle";
    this.error = options.error ?? null;
    this.disabled = Boolean(options.disabled);
    this.readonly = Boolean(options.readonly);
    this.required = Boolean(options.required);
    this.onChange = typeof options.onChange === "function" ? options.onChange : () => {};
    this.onRetry = typeof options.onRetry === "function" ? options.onRetry : () => {};

    this.fieldError = "";
    this.initialValidated = false;

    this._renderSkeleton();
    this._syncUI();
  }

  _renderSkeleton() {
    this.container.innerHTML = `
      <div class="address-picker">
        <div class="load-error-box hidden" data-role="load-error-box">
          <span data-role="load-error-text"></span>
          <button type="button" class="btn-retry" data-role="retry-btn">重試</button>
        </div>
        <div class="picker-fields">
          <div class="field-group">
            <label>郵遞區號</label>
            <input type="text" data-role="zip-input" placeholder="例如 244" autocomplete="off">
          </div>
          <div class="field-group">
            <label>縣市</label>
            <select data-role="city-select">
              <option value="">請選擇縣市</option>
            </select>
          </div>
          <div class="field-group">
            <label>行政區</label>
            <select data-role="district-select">
              <option value="">請選擇行政區</option>
            </select>
          </div>
        </div>
        <div class="picker-message" data-role="message" aria-live="polite"></div>
      </div>
    `;

    this.loadErrorBox = this.container.querySelector('[data-role="load-error-box"]');
    this.loadErrorText = this.container.querySelector('[data-role="load-error-text"]');
    this.retryBtn = this.container.querySelector('[data-role="retry-btn"]');
    this.zipInput = this.container.querySelector('[data-role="zip-input"]');
    this.citySelect = this.container.querySelector('[data-role="city-select"]');
    this.districtSelect = this.container.querySelector('[data-role="district-select"]');
    this.messageEl = this.container.querySelector('[data-role="message"]');

    this.retryBtn.addEventListener("click", () => {
      if (this.status === "loading") return;
      this.onRetry();
    });

    this.zipInput.addEventListener("input", (e) => this._handleZipInput(e.target.value));
    this.citySelect.addEventListener("change", (e) => this._handleCityChange(e.target.value));
    this.districtSelect.addEventListener("change", (e) => this._handleDistrictChange(e.target.value));
  }

  _isInteractive() {
    return this.status === "ready" && !this.disabled && !this.readonly;
  }

  _emitChangeIfChanged(nextValue) {
    const changed =
      nextValue.zipCode !== this.value.zipCode ||
      nextValue.city !== this.value.city ||
      nextValue.district !== this.value.district;

    this.value = { ...nextValue };
    this._syncUI();

    if (changed) {
      this.onChange({ ...this.value });
    }
  }

  // 父頁面更新 props（records / status / error / disabled / readonly）
  setProps(nextProps) {
    const prevStatus = this.status;
    if ("records" in nextProps) this.records = Array.isArray(nextProps.records) ? nextProps.records : [];
    if ("status" in nextProps) this.status = nextProps.status;
    if ("error" in nextProps) this.error = nextProps.error;
    if ("disabled" in nextProps) this.disabled = Boolean(nextProps.disabled);
    if ("readonly" in nextProps) this.readonly = Boolean(nextProps.readonly);
    if ("required" in nextProps) this.required = Boolean(nextProps.required);

    // 載入成功且尚未檢查過初始地址時進行驗證
    if (this.status === "ready" && prevStatus !== "ready" && !this.initialValidated) {
      this.initialValidated = true;
      this._validateInitialValue();
    } else {
      this._syncUI();
    }
  }

  // 父頁面重設：清空三欄與欄位訊息，不發送 change
  resetByParent() {
    this.value = { zipCode: "", city: "", district: "" };
    this.fieldError = "";
    this._syncUI();
  }

  // 供測試或外部強制傳入無效行政區情境（案例 15）
  selectDistrictProgrammatically(district) {
    this._handleDistrictChange(district);
  }

  _validateInitialValue() {
    const { zipCode, city, district } = this.value;
    const isAllEmpty = zipCode === "" && city === "" && district === "";
    if (isAllEmpty) {
      this._syncUI();
      return;
    }

    const matched = this.records.find(
      (r) => r.zipCode === zipCode && r.city === city && r.district === district
    );

    if (matched) {
      this.fieldError = "";
      this._syncUI();
    } else {
      this.fieldError = "初始地址無效";
      this._emitChangeIfChanged({ zipCode: "", city: "", district: "" });
    }
  }

  _handleZipInput(rawZip) {
    if (!this._isInteractive()) return;

    if (rawZip === "") {
      this.fieldError = "";
      this._emitChangeIfChanged({ zipCode: "", city: "", district: "" });
      return;
    }

    // 1~2 個半形數字：保留輸入，清空縣市與行政區，不顯示錯誤
    if (/^[0-9]{1,2}$/.test(rawZip)) {
      this.fieldError = "";
      this._emitChangeIfChanged({ zipCode: rawZip, city: "", district: "" });
      return;
    }

    // 非三個半形數字（如 ABC、全形 ２４４、超過三碼）
    if (!/^[0-9]{3}$/.test(rawZip)) {
      this.fieldError = "請輸入三個半形數字";
      this._emitChangeIfChanged({ zipCode: rawZip, city: "", district: "" });
      return;
    }

    // 恰為三個半形數字，查詢本機 records
    const found = this.records.find((r) => r.zipCode === rawZip);
    if (!found) {
      this.fieldError = "查無對應地址";
      this._emitChangeIfChanged({ zipCode: rawZip, city: "", district: "" });
      return;
    }

    // 找到對應資料，一次回填三欄
    this.fieldError = "";
    this._emitChangeIfChanged({
      zipCode: found.zipCode,
      city: found.city,
      district: found.district,
    });
  }

  _handleCityChange(newCity) {
    if (!this._isInteractive()) return;

    // 重選相同縣市：保持原值，不清空、不重複通知
    if (newCity === this.value.city) {
      return;
    }

    // 清空縣市
    if (newCity === "") {
      this.fieldError = "";
      this._emitChangeIfChanged({ zipCode: "", city: "", district: "" });
      return;
    }

    // 切換為新縣市：保留新縣市，清空郵遞區號與行政區
    this.fieldError = "";
    this._emitChangeIfChanged({ zipCode: "", city: newCity, district: "" });
  }

  _handleDistrictChange(newDistrict) {
    if (!this._isInteractive()) return;

    // 清空行政區：保留縣市，清空郵遞區號與行政區
    if (newDistrict === "") {
      this.fieldError = "";
      this._emitChangeIfChanged({
        zipCode: "",
        city: this.value.city,
        district: "",
      });
      return;
    }

    // 以 city + district 查本機 records
    const found = this.records.find(
      (r) => r.city === this.value.city && r.district === newDistrict
    );

    if (!found) {
      this.fieldError = "請重新選擇行政區";
      this._emitChangeIfChanged({
        zipCode: "",
        city: this.value.city,
        district: "",
      });
      return;
    }

    this.fieldError = "";
    this._emitChangeIfChanged({
      zipCode: found.zipCode,
      city: found.city,
      district: found.district,
    });
  }

  _syncUI() {
    const canEdit = this._isInteractive();

    // 載入錯誤提示區塊
    if (this.status === "error" && this.error) {
      this.loadErrorBox.classList.remove("hidden");
      this.loadErrorText.textContent = this.error;
    } else {
      this.loadErrorBox.classList.add("hidden");
      this.loadErrorText.textContent = "";
    }

    // 停用與唯讀控制
    const isFieldDisabled = this.status !== "ready" || this.disabled || this.readonly;
    this.zipInput.disabled = this.status !== "ready" || this.disabled;
    this.zipInput.readOnly = this.readonly;
    this.zipInput.required = this.required;

    this.citySelect.disabled = isFieldDisabled;
    this.citySelect.required = this.required;

    this.districtSelect.disabled = isFieldDisabled;
    this.districtSelect.required = this.required;

    // 產生縣市選項（去重）
    const cities = [...new Set(this.records.map((r) => r.city))];
    this.citySelect.innerHTML = `<option value="">請選擇縣市</option>` +
      cities.map((c) => `<option value="${c}">${c}</option>`).join("");

    // 產生行政區選項（依目前 city 篩選）
    const districts = this.value.city
      ? this.records.filter((r) => r.city === this.value.city).map((r) => r.district)
      : [];
    this.districtSelect.innerHTML = `<option value="">請選擇行政區</option>` +
      districts.map((d) => `<option value="${d}">${d}</option>`).join("");

    // 同步三欄數值
    if (this.zipInput.value !== this.value.zipCode) {
      this.zipInput.value = this.value.zipCode;
    }
    this.citySelect.value = this.value.city;
    this.districtSelect.value = this.value.district;

    // 狀態與錯誤訊息
    if (this.status === "loading") {
      this.messageEl.textContent = "地址資料載入中...";
      this.messageEl.className = "picker-message info";
    } else if (this.fieldError) {
      this.messageEl.textContent = this.fieldError;
      this.messageEl.className = "picker-message error";
    } else {
      this.messageEl.textContent = "";
      this.messageEl.className = "picker-message";
    }
  }
}

/**
 * 應用程式層級共享狀態與初始化（規格第 3、7 節）
 */
const appStore = {
  records: [],
  loadState: {
    status: "idle",
    error: null,
    version: null,
  },
  inFlightPromise: null,
  requestCount: 0,
  pickers: [],
};

function updateGlobalStatusUI() {
  const statusEl = document.getElementById("global-status");
  const versionEl = document.getElementById("global-version");
  const countEl = document.getElementById("request-count");

  if (statusEl) statusEl.textContent = appStore.loadState.status;
  if (versionEl) versionEl.textContent = appStore.loadState.version ?? "-";
  if (countEl) countEl.textContent = String(appStore.requestCount);

  for (const picker of appStore.pickers) {
    picker.setProps({
      records: appStore.records,
      status: appStore.loadState.status,
      error: appStore.loadState.error,
    });
  }
}

async function fetchAddressData() {
  // 載入中共用同一個進行中的請求（規格第 7 節）
  if (appStore.inFlightPromise) {
    return appStore.inFlightPromise;
  }

  appStore.loadState.status = "loading";
  appStore.loadState.error = null;
  updateGlobalStatusUI();

  appStore.requestCount += 1;
  updateGlobalStatusUI();

  appStore.inFlightPromise = (async () => {
    try {
      const response = await fetch("/api/address-data");
      if (!response.ok) {
        throw new Error("HTTP error");
      }
      const data = await response.json();
      if (!validateApiPayload(data)) {
        throw new Error("Invalid payload");
      }

      appStore.records = data.records;
      appStore.loadState = {
        status: "ready",
        error: null,
        version: data.version,
      };
    } catch (_err) {
      appStore.records = [];
      appStore.loadState = {
        status: "error",
        error: "地址資料載入失敗，請重試",
        version: null,
      };
    } finally {
      appStore.inFlightPromise = null;
      updateGlobalStatusUI();
    }
  })();

  return appStore.inFlightPromise;
}

document.addEventListener("DOMContentLoaded", () => {
  // 讀取 URL query 參數以支援測試案例 14（初始值驗證）
  const params = new URLSearchParams(window.location.search);
  const initialA = {
    zipCode: params.get("zipA") ?? "",
    city: params.get("cityA") ?? "",
    district: params.get("districtA") ?? "",
  };

  let changeCountA = 0;
  let changeCountB = 0;

  const pickerA = new AddressPicker(document.getElementById("picker-a"), {
    records: appStore.records,
    value: initialA,
    status: appStore.loadState.status,
    error: appStore.loadState.error,
    onChange: (newVal) => {
      changeCountA += 1;
      document.getElementById("output-a").textContent = JSON.stringify(newVal);
      document.getElementById("change-count-a").textContent = String(changeCountA);
    },
    onRetry: () => fetchAddressData(),
  });

  const pickerB = new AddressPicker(document.getElementById("picker-b"), {
    records: appStore.records,
    value: { zipCode: "", city: "", district: "" },
    status: appStore.loadState.status,
    error: appStore.loadState.error,
    onChange: (newVal) => {
      changeCountB += 1;
      document.getElementById("output-b").textContent = JSON.stringify(newVal);
      document.getElementById("change-count-b").textContent = String(changeCountB);
    },
    onRetry: () => fetchAddressData(),
  });

  appStore.pickers.push(pickerA, pickerB);
  // 暴露給 E2E 測試腳本檢查內部狀態與特殊操作
  window.__demoPickers = { pickerA, pickerB, appStore };

  // 示範頁控制按鈕
  document.getElementById("btn-reset-a").addEventListener("click", () => {
    pickerA.resetByParent();
    document.getElementById("output-a").textContent = JSON.stringify(pickerA.value);
  });

  document.getElementById("btn-toggle-disabled-a").addEventListener("click", () => {
    pickerA.setProps({ disabled: !pickerA.disabled });
  });

  document.getElementById("btn-toggle-readonly-a").addEventListener("click", () => {
    pickerA.setProps({ readonly: !pickerA.readonly });
  });

  document.getElementById("btn-reset-b").addEventListener("click", () => {
    pickerB.resetByParent();
    document.getElementById("output-b").textContent = JSON.stringify(pickerB.value);
  });

  // 應用內分頁切換（不重新載入資料）
  const tabForms = document.getElementById("tab-forms");
  const tabAbout = document.getElementById("tab-about");
  const viewForms = document.getElementById("view-forms");
  const viewAbout = document.getElementById("view-about");

  tabForms.addEventListener("click", () => {
    tabForms.classList.add("active");
    tabAbout.classList.remove("active");
    viewForms.classList.remove("hidden");
    viewAbout.classList.add("hidden");
  });

  tabAbout.addEventListener("click", () => {
    tabAbout.classList.add("active");
    tabForms.classList.remove("active");
    viewAbout.classList.remove("hidden");
    viewForms.classList.add("hidden");
  });

  // 頁面開啟時載入一次資料
  fetchAddressData();
});