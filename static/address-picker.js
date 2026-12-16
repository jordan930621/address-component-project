/**
 * 可重複使用的地址選擇器組件（規格第 4～6 節）
 *
 * props：records、value、status（必要）；error、disabled、readonly、required（可省略）
 * 事件：onChange({ zipCode, city, district })、onRetry()
 * 父頁面以 setProps() 更新 props；組件不修改傳入的資料，也不呼叫 API。
 */
const LOAD_ERROR_TEXT = "地址資料載入失敗，請重試";
const EMPTY_ADDRESS = Object.freeze({ zipCode: "", city: "", district: "" });

function toAddress(value) {
  return {
    zipCode: value?.zipCode ?? "",
    city: value?.city ?? "",
    district: value?.district ?? "",
  };
}

function isSameAddress(a, b) {
  return a.zipCode === b.zipCode && a.city === b.city && a.district === b.district;
}

let pickerSequence = 0;

class AddressPicker {
  constructor(container, options = {}) {
    this.container = container;
    this.records = Array.isArray(options.records) ? options.records : [];
    this.value = toAddress(options.value);
    this.status = options.status ?? "idle";
    this.error = options.error ?? null;
    this.disabled = Boolean(options.disabled);
    this.readonly = Boolean(options.readonly);
    this.required = Boolean(options.required);
    this.onChange = typeof options.onChange === "function" ? options.onChange : () => {};
    this.onRetry = typeof options.onRetry === "function" ? options.onRetry : () => {};

    this.fieldError = "";
    this.initialValidated = false;
    this.notifying = false;

    this._renderSkeleton();
    this._refresh();
  }

  _renderSkeleton() {
    const id = `address-picker-${++pickerSequence}`;
    this.container.innerHTML = `
      <div class="address-picker">
        <div class="load-error-box hidden" data-role="load-error-box" role="alert">
          <span data-role="load-error-text"></span>
          <button type="button" class="btn-retry" data-role="retry-btn">重試</button>
        </div>
        <div class="picker-fields">
          <div class="field-group">
            <label for="${id}-zip">郵遞區號<span class="required-mark" data-role="required-mark" aria-hidden="true"> *</span></label>
            <input type="text" id="${id}-zip" data-role="zip-input" aria-describedby="${id}-message" placeholder="例如 244" autocomplete="off">
          </div>
          <div class="field-group">
            <label for="${id}-city">縣市<span class="required-mark" data-role="required-mark" aria-hidden="true"> *</span></label>
            <select id="${id}-city" data-role="city-select" aria-describedby="${id}-message">
              <option value="">請選擇縣市</option>
            </select>
          </div>
          <div class="field-group">
            <label for="${id}-district">行政區<span class="required-mark" data-role="required-mark" aria-hidden="true"> *</span></label>
            <select id="${id}-district" data-role="district-select" aria-describedby="${id}-message">
              <option value="">請選擇行政區</option>
            </select>
          </div>
        </div>
        <div class="picker-message" id="${id}-message" data-role="message" aria-live="polite"></div>
      </div>
    `;

    this.loadErrorBox = this.container.querySelector('[data-role="load-error-box"]');
    this.loadErrorText = this.container.querySelector('[data-role="load-error-text"]');
    this.retryBtn = this.container.querySelector('[data-role="retry-btn"]');
    this.zipInput = this.container.querySelector('[data-role="zip-input"]');
    this.citySelect = this.container.querySelector('[data-role="city-select"]');
    this.districtSelect = this.container.querySelector('[data-role="district-select"]');
    this.requiredMarks = this.container.querySelectorAll('[data-role="required-mark"]');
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
    const changed = !isSameAddress(nextValue, this.value);

    this.value = { ...nextValue };
    this._syncUI();

    if (changed) {
      this.notifying = true;
      try {
        this.onChange({ ...this.value });
      } finally {
        this.notifying = false;
      }
    }
  }

  // 父頁面更新 props；傳入 value 不會回送 change
  setProps(nextProps) {
    if ("records" in nextProps) this.records = Array.isArray(nextProps.records) ? nextProps.records : [];
    if ("status" in nextProps) this.status = nextProps.status;
    if ("error" in nextProps) this.error = nextProps.error;
    if ("disabled" in nextProps) this.disabled = Boolean(nextProps.disabled);
    if ("readonly" in nextProps) this.readonly = Boolean(nextProps.readonly);
    if ("required" in nextProps) this.required = Boolean(nextProps.required);
    if ("value" in nextProps) {
      const nextValue = toAddress(nextProps.value);
      // 父頁面改值或重設為空白時清除欄位訊息；
      // 若只是在 onChange 中把同一個值傳回來，則保留剛產生的訊息。
      const isReset = isSameAddress(nextValue, EMPTY_ADDRESS) && !this.notifying;
      if (isReset || !isSameAddress(nextValue, this.value)) this.fieldError = "";
      this.value = nextValue;
    }
    this._refresh();
  }

  // 資料首次就緒時驗證一次初始地址，其餘情況只同步畫面
  _refresh() {
    if (this.status === "ready" && !this.initialValidated) {
      this.initialValidated = true;
      this._validateInitialValue();
    } else {
      this._syncUI();
    }
  }

  _validateInitialValue() {
    const isValid =
      isSameAddress(this.value, EMPTY_ADDRESS) ||
      this.records.some((record) => isSameAddress(record, this.value));

    this.fieldError = isValid ? "" : "初始地址無效";
    this._emitChangeIfChanged(isValid ? this.value : EMPTY_ADDRESS);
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

  _setOptions(select, placeholder, names) {
    select.replaceChildren(new Option(placeholder, ""), ...names.map((name) => new Option(name, name)));
  }

  _syncUI() {
    // 載入錯誤提示區塊
    if (this.status === "error") {
      this.loadErrorBox.classList.remove("hidden");
      this.loadErrorText.textContent = this.error ?? LOAD_ERROR_TEXT;
    } else {
      this.loadErrorBox.classList.add("hidden");
      this.loadErrorText.textContent = "";
    }

    // 停用與唯讀控制
    const isFieldDisabled = !this._isInteractive();
    this.zipInput.disabled = this.status !== "ready" || this.disabled;
    this.zipInput.readOnly = this.readonly;
    this.zipInput.required = this.required;

    this.citySelect.disabled = isFieldDisabled;
    this.citySelect.required = this.required;

    this.districtSelect.disabled = isFieldDisabled;
    this.districtSelect.required = this.required;
    this.requiredMarks.forEach((mark) => mark.classList.toggle("hidden", !this.required));

    // 產生縣市選項（去重）
    const cities = [...new Set(this.records.map((r) => r.city))];
    this._setOptions(this.citySelect, "請選擇縣市", cities);

    // 產生行政區選項（依目前 city 篩選）
    const districts = this.value.city
      ? this.records.filter((r) => r.city === this.value.city).map((r) => r.district)
      : [];
    this._setOptions(this.districtSelect, "請選擇行政區", districts);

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
