/**
 * 示範頁：負責取得地址資料、保存各表單的值、處理重試與重設（規格第 3、4、7 節）。
 * 地址連動邏輯全部在 address-picker.js。
 */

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

// 同一網頁應用內共用：地址清單、載入狀態與進行中的請求
const appStore = {
  records: [],
  loadState: { status: "idle", error: null, version: null },
  inFlightPromise: null,
  requestCount: 0,
};

// 每個表單各自一份：目前值、change 次數與組件
const forms = [];

function renderStore() {
  document.getElementById("global-status").textContent = appStore.loadState.status;
  document.getElementById("global-version").textContent = appStore.loadState.version ?? "-";
  document.getElementById("request-count").textContent = String(appStore.requestCount);

  for (const form of forms) {
    form.picker.setProps({
      records: appStore.records,
      status: appStore.loadState.status,
      error: appStore.loadState.error,
    });
  }
}

async function requestAddressData() {
  try {
    const response = await fetch("/api/address-data");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!validateApiPayload(data)) throw new Error("Invalid payload");

    appStore.records = data.records;
    appStore.loadState = { status: "ready", error: null, version: data.version };
  } catch (error) {
    console.warn("地址資料載入失敗", error);
    appStore.records = [];
    appStore.loadState = { status: "error", error: "地址資料載入失敗，請重試", version: null };
  } finally {
    appStore.inFlightPromise = null;
  }
  renderStore();
}

function fetchAddressData() {
  // 載入中共用同一個進行中的請求
  if (!appStore.inFlightPromise) {
    appStore.requestCount += 1;
    appStore.loadState = { status: "loading", error: null, version: null };
    appStore.inFlightPromise = requestAddressData();
    renderStore();
  }
  return appStore.inFlightPromise;
}

function createForm(key, { value, required = false }) {
  const output = document.getElementById(`output-${key}`);
  const changeCount = document.getElementById(`change-count-${key}`);
  const form = { value, changes: 0, picker: null };

  const renderForm = () => {
    output.textContent = JSON.stringify(form.value);
    changeCount.textContent = String(form.changes);
  };

  form.picker = new AddressPicker(document.getElementById(`picker-${key}`), {
    records: appStore.records,
    value: form.value,
    status: appStore.loadState.status,
    error: appStore.loadState.error,
    required,
    onChange: (nextValue) => {
      form.value = nextValue;
      form.changes += 1;
      renderForm();
    },
    onRetry: fetchAddressData,
  });

  document.getElementById(`btn-reset-${key}`).addEventListener("click", () => {
    form.value = { zipCode: "", city: "", district: "" };
    form.picker.setProps({ value: form.value });
    renderForm();
  });

  renderForm();
  forms.push(form);
  return form;
}

function setupTabs() {
  const names = ["forms", "about"];
  for (const name of names) {
    document.getElementById(`tab-${name}`).addEventListener("click", () => {
      for (const other of names) {
        document.getElementById(`tab-${other}`).classList.toggle("active", other === name);
        document.getElementById(`view-${other}`).classList.toggle("hidden", other !== name);
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // 可用網址參數帶入表單 A 的初始地址，例如 ?zipA=244&cityA=新北市&districtA=林口區
  const params = new URLSearchParams(window.location.search);
  const formA = createForm("a", {
    value: {
      zipCode: params.get("zipA") ?? "",
      city: params.get("cityA") ?? "",
      district: params.get("districtA") ?? "",
    },
    required: true,
  });
  createForm("b", { value: { zipCode: "", city: "", district: "" } });

  document.getElementById("btn-toggle-disabled-a").addEventListener("click", () => {
    formA.picker.setProps({ disabled: !formA.picker.disabled });
  });
  document.getElementById("btn-toggle-readonly-a").addEventListener("click", () => {
    formA.picker.setProps({ readonly: !formA.picker.readonly });
  });

  setupTabs();
  fetchAddressData();
});
