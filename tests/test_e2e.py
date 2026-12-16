import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

API_PATTERN = "**/api/address-data"
ROOT = Path(__file__).resolve().parent.parent
EMPTY = '{"zipCode":"","city":"","district":""}'
LOAD_ERROR = "地址資料載入失敗，請重試"


@pytest.fixture(scope="session")
def base_url():
    """以空閒連接埠啟動本專案的 FastAPI 伺服器，測試結束後關閉。"""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    # 輸出不可接 PIPE 而不讀取：緩衝區寫滿後伺服器會卡住。
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(75):
            if proc.poll() is not None:
                pytest.fail(f"伺服器啟動失敗，exit code {proc.returncode}")
            try:
                urllib.request.urlopen(f"{url}/api/address-data", timeout=1).close()
                break
            except OSError:
                time.sleep(0.2)
        else:
            pytest.fail("伺服器未在時限內就緒")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def expect_fields_disabled(page: Page):
    for root in ("#picker-a", "#picker-b"):
        for role in ("zip-input", "city-select", "district-select"):
            expect(page.locator(f'{root} [data-role="{role}"]')).to_be_disabled()


def get_picker_a(page: Page):
    root = page.locator("#picker-a")
    return (
        root.locator('[data-role="zip-input"]'),
        root.locator('[data-role="city-select"]'),
        root.locator('[data-role="district-select"]'),
        root.locator('[data-role="message"]'),
        root.locator('[data-role="load-error-box"]'),
        root.locator('[data-role="retry-btn"]'),
    )


def get_picker_b(page: Page):
    root = page.locator("#picker-b")
    return (
        root.locator('[data-role="zip-input"]'),
        root.locator('[data-role="city-select"]'),
        root.locator('[data-role="district-select"]'),
        root.locator('[data-role="message"]'),
        root.locator('[data-role="load-error-box"]'),
        root.locator('[data-role="retry-btn"]'),
    )


def test_case_01_load_six_records(page: Page):
    """案例 1：載入題目六筆地址資料"""
    held = []
    page.route(API_PATTERN, lambda route: held.append(route))
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("loading")
    expect_fields_disabled(page)

    page.locator("#btn-toggle-disabled-a").click()
    held[0].continue_()
    expect(page.locator("#global-status")).to_have_text("ready")
    expect(page.locator("#global-version")).to_have_text("sample-v1")

    # disabled 的表單 A 載入後仍不可編輯，表單 B 可編輯
    zip_a, _, _, _, _, _ = get_picker_a(page)
    zip_b, city_b, dist_b, _, _, _ = get_picker_b(page)
    expect(zip_a).to_be_disabled()
    expect(zip_b).to_be_enabled()
    expect(city_b).to_be_enabled()
    expect(dist_b).to_be_enabled()
    assert city_b.locator("option").all_inner_texts() == ["請選擇縣市", "新北市", "臺北市"]
    assert len(held) == 1


RECORD = {"zipCode": "244", "city": "新北市", "district": "林口區"}


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(None, id="connection-failed"),
        pytest.param("not json", id="not-json"),
        pytest.param({"version": "sample-v1", "records": []}, id="empty-records"),
        pytest.param({"version": "", "records": [RECORD]}, id="empty-version"),
        pytest.param({"version": "v", "records": [{**RECORD, "zipCode": 244}]}, id="zip-not-string"),
        pytest.param({"version": "v", "records": [{**RECORD, "zipCode": "２４４"}]}, id="zip-full-width"),
        pytest.param({"version": "v", "records": [{**RECORD, "city": ""}]}, id="empty-city"),
        pytest.param({"version": "v", "records": [RECORD, {**RECORD, "district": "板橋區"}]}, id="duplicate-zip"),
        pytest.param({"version": "v", "records": [RECORD, {**RECORD, "zipCode": "220"}]}, id="duplicate-pair"),
    ],
)
def test_case_02_load_failure_and_invalid_data(page: Page, body):
    """案例 2：連線失敗、空資料或資料格式不正確"""
    if body is None:
        page.route(API_PATTERN, lambda route: route.abort())
    else:
        text = body if isinstance(body, str) else json.dumps(body)
        page.route(API_PATTERN, lambda route: route.fulfill(content_type="application/json", body=text))
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("error")
    _, city_a, _, _, err_box, retry_btn = get_picker_a(page)
    expect(err_box).to_contain_text(LOAD_ERROR)
    expect(retry_btn).to_be_visible()
    expect_fields_disabled(page)
    assert city_a.locator("option").all_inner_texts() == ["請選擇縣市"]


def test_case_03_retry_after_failure(page: Page):
    """案例 3：按重試"""
    fail_once = {"failed": False}

    def handle_route(route):
        if not fail_once["failed"]:
            fail_once["failed"] = True
            route.abort()
        else:
            route.continue_()

    page.route("**/api/address-data", handle_route)
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("error")

    zip_a, _, _, _, err_box, retry_btn = get_picker_a(page)
    retry_btn.click()

    expect(page.locator("#global-status")).to_have_text("ready")
    expect(err_box).to_be_hidden()
    expect(zip_a).to_be_enabled()


def test_case_04_input_244(page: Page):
    """案例 4：輸入 244"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    zip_a.fill("244")
    expect(zip_a).to_have_value("244")
    expect(city_a).to_have_value("新北市")
    expect(dist_a).to_have_value("林口區")
    options = dist_a.locator("option").all_inner_texts()
    assert options == ["請選擇行政區", "林口區", "板橋區", "三重區"]


def test_case_05_change_city_to_taipei(page: Page):
    """案例 5：改選臺北市"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    zip_a.fill("244")
    city_a.select_option("臺北市")
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("臺北市")
    expect(dist_a).to_have_value("")
    options = dist_a.locator("option").all_inner_texts()
    assert options == ["請選擇行政區", "松山區", "信義區", "大安區"]


def test_case_06_select_songshan(page: Page):
    """案例 6：選擇松山區"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    city_a.select_option("臺北市")
    dist_a.select_option("松山區")
    expect(zip_a).to_have_value("105")
    expect(city_a).to_have_value("臺北市")
    expect(dist_a).to_have_value("松山區")


def test_case_07_clear_zip(page: Page):
    """案例 7：清空郵遞區號"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("999")
    expect(msg_a).to_have_text("查無對應地址")

    zip_a.fill("")
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("")
    assert dist_a.locator("option").all_inner_texts() == ["請選擇行政區"]


def test_case_08_partial_zip_24(page: Page):
    """案例 8：郵遞區號改為 24（1～2 個半形數字）"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("244")
    expect(city_a).to_have_value("新北市")

    zip_a.fill("24")
    expect(zip_a).to_have_value("24")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("")


def test_case_09_invalid_zip_format(page: Page):
    """案例 9：輸入 ABC、全形 ２４４ 或超過三碼"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    for bad_input in ["ABC", "２４４", "2441"]:
        zip_a.fill(bad_input)
        expect(zip_a).to_have_value(bad_input)
        expect(city_a).to_have_value("")
        expect(dist_a).to_have_value("")
        expect(msg_a).to_have_text("請輸入三個半形數字")


def test_case_10_zip_not_found_999(page: Page):
    """案例 10：輸入 999，records 查不到"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("999")
    expect(zip_a).to_have_value("999")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("查無對應地址")


def test_case_11_reselect_same_city(page: Page):
    """案例 11：重選相同的新北市"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    zip_a.fill("244")
    expect(page.locator("#change-count-a")).to_have_text("1")

    city_a.select_option("新北市")
    expect(zip_a).to_have_value("244")
    expect(city_a).to_have_value("新北市")
    expect(dist_a).to_have_value("林口區")
    expect(page.locator("#change-count-a")).to_have_text("1")


def test_case_12_clear_city(page: Page):
    """案例 12：清空縣市"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("244")
    city_a.select_option("")
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("")
    assert dist_a.locator("option").all_inner_texts() == ["請選擇行政區"]


def test_case_13_clear_district(page: Page):
    """案例 13：清空行政區"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("105")
    dist_a.select_option("")
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("臺北市")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("")


def test_case_14_initial_value_validation(page: Page):
    """案例 14：檢查初始值是否全空或與同一筆 records 一致"""
    # 1. 無效初始值（244 卻配臺北市）
    page.goto("/?zipA=244&cityA=臺北市&districtA=松山區")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("初始地址無效")
    expect(page.locator("#change-count-a")).to_have_text("1")
    expect(page.locator("#output-a")).to_have_text(EMPTY)

    # 2. 有效初始值（244／新北市／林口區）
    page.goto("/?zipA=244&cityA=新北市&districtA=林口區")
    expect(page.locator("#global-status")).to_have_text("ready")
    expect(zip_a).to_have_value("244")
    expect(city_a).to_have_value("新北市")
    expect(dist_a).to_have_value("林口區")
    expect(msg_a).to_have_text("")
    expect(page.locator("#change-count-a")).to_have_text("0")
    expect(page.locator("#output-a")).to_have_text('{"zipCode":"244","city":"新北市","district":"林口區"}')


def test_case_15_invalid_district_for_city(page: Page):
    """案例 15：收到無效行政區選擇"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("105")
    # 模擬選單送出不屬於臺北市的行政區「林口區」
    dist_a.evaluate("""el => {
        el.add(new Option("林口區", "林口區"));
        el.value = "林口區";
        el.dispatchEvent(new Event("change", { bubbles: true }));
    }""")
    expect(city_a).to_have_value("臺北市")
    expect(zip_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("請重新選擇行政區")
    expect(page.locator("#change-count-a")).to_have_text("2")
    expect(page.locator("#output-a")).to_have_text('{"zipCode":"","city":"臺北市","district":""}')


def test_case_16_two_forms_independent(page: Page):
    """案例 16：兩個表單互不影響"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)
    zip_b, city_b, dist_b, _, _, _ = get_picker_b(page)

    zip_a.fill("244")
    city_b.select_option("臺北市")
    dist_b.select_option("松山區")

    expect(zip_a).to_have_value("244")
    expect(city_a).to_have_value("新北市")
    expect(dist_a).to_have_value("林口區")

    expect(zip_b).to_have_value("105")
    expect(city_b).to_have_value("臺北市")
    expect(dist_b).to_have_value("松山區")
    expect(page.locator("#request-count")).to_have_text("1")


def test_case_17_autofill_no_reverse_clear(page: Page):
    """案例 17：系統回填不反向清空"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    zip_a.fill("244")
    expect(page.locator("#change-count-a")).to_have_text("1")
    expect(page.locator("#output-a")).to_have_text('{"zipCode":"244","city":"新北市","district":"林口區"}')
    expect(zip_a).to_have_value("244")
    expect(city_a).to_have_value("新北市")
    expect(dist_a).to_have_value("林口區")


def test_case_18_disabled_and_readonly(page: Page):
    """案例 18：停用與唯讀"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    zip_a.fill("244")

    def try_to_edit():
        # force：略過 Playwright 的可編輯檢查，直接用滑鼠與鍵盤嘗試
        zip_a.click(force=True)
        page.keyboard.type("9")
        for select, option in ((city_a, "臺北市"), (dist_a, "板橋區")):
            select.evaluate("""(el, v) => {
                el.value = v;
                el.dispatchEvent(new Event("change", { bubbles: true }));
            }""", option)
        expect(zip_a).to_have_value("244")
        expect(page.locator("#output-a")).to_have_text('{"zipCode":"244","city":"新北市","district":"林口區"}')
        expect(page.locator("#change-count-a")).to_have_text("1")

    # 測試 disabled
    page.locator("#btn-toggle-disabled-a").click()
    expect(zip_a).to_be_disabled()
    expect(city_a).to_be_disabled()
    expect(dist_a).to_be_disabled()
    try_to_edit()

    # 還原 disabled，測試 readonly
    page.locator("#btn-toggle-disabled-a").click()
    page.locator("#btn-toggle-readonly-a").click()
    expect(zip_a).to_have_attribute("readonly", "")
    expect(city_a).to_be_disabled()
    expect(dist_a).to_be_disabled()
    try_to_edit()


def test_case_19_parent_reset(page: Page):
    """案例 19：父頁面重設"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("999")
    expect(msg_a).to_have_text("查無對應地址")
    expect(page.locator("#change-count-a")).to_have_text("1")

    # 父頁面重設不觸發 change
    page.locator("#btn-reset-a").click()
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("")
    expect(page.locator("#change-count-a")).to_have_text("1")
    expect(page.locator("#output-a")).to_have_text(EMPTY)


def test_case_20_invalid_and_partial_emit_change(page: Page):
    """案例 20：錯誤與不完整輸入也通知父頁面"""
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, _, _, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("244")
    expect(page.locator("#change-count-a")).to_have_text("1")

    zip_a.fill("24")
    expect(page.locator("#change-count-a")).to_have_text("2")
    expect(page.locator("#output-a")).to_have_text('{"zipCode":"24","city":"","district":""}')
    expect(msg_a).to_have_text("")

    zip_a.fill("ABC")
    expect(page.locator("#change-count-a")).to_have_text("3")
    expect(page.locator("#output-a")).to_have_text('{"zipCode":"ABC","city":"","district":""}')
    expect(msg_a).to_have_text("請輸入三個半形數字")

    zip_a.fill("999")
    expect(page.locator("#change-count-a")).to_have_text("4")
    expect(page.locator("#output-a")).to_have_text('{"zipCode":"999","city":"","district":""}')
    expect(msg_a).to_have_text("查無對應地址")


def test_case_21_shared_request_retry_and_reload(page: Page):
    """案例 21：共用請求、重試與重新整理"""
    held = []
    page.route(API_PATTERN, lambda route: held.append(route))
    page.goto("/")
    expect(page.locator("#global-status")).to_have_text("loading")
    held[0].abort()
    expect(page.locator("#global-status")).to_have_text("error")
    assert len(held) == 1  # 兩組選擇器共用一次請求

    # 按重試；載入中兩組選擇器再次觸發重試都不新增請求
    retry_a = get_picker_a(page)[5]
    retry_b = get_picker_b(page)[5]
    retry_a.click()
    expect(page.locator("#global-status")).to_have_text("loading")
    expect(get_picker_a(page)[4]).to_be_hidden()
    retry_a.dispatch_event("click")
    retry_b.dispatch_event("click")
    page.evaluate("fetchAddressData(); null")
    held[1].continue_()
    expect(page.locator("#global-status")).to_have_text("ready")
    assert len(held) == 2

    # 欄位操作與切換應用內頁面不新增請求，並沿用已選的值
    zip_a = get_picker_a(page)[0]
    zip_a.fill("244")
    page.locator("#tab-about").click()
    expect(page.locator("#view-forms")).to_be_hidden()
    page.locator("#tab-forms").click()
    expect(zip_a).to_have_value("244")
    assert len(held) == 2

    # 重新整理瀏覽器再新增 1 次請求
    page.reload()
    expect(page.locator("#global-status")).to_have_text("loading")
    held[2].continue_()
    expect(page.locator("#global-status")).to_have_text("ready")
    assert len(held) == 3


# --- 組件契約（規格第 4 節），不透過示範頁 ---

MOUNT = """options => {
    const host = document.createElement("div");
    host.id = "extra";
    document.body.append(host);
    window.events = [];
    window.extra = new AddressPicker(host, {
        ...options,
        onChange: value => {
            window.events.push(value);
            if (options.echo) window.extra?.setProps({ value });
        },
    });
}"""


def test_component_validates_initial_value_when_mounted_after_ready(page: Page):
    """資料已就緒後才建立的組件，同樣要驗證初始地址並通知一次。"""
    page.goto("/")
    page.evaluate(MOUNT, {"records": [RECORD], "status": "ready", "value": {**RECORD, "city": "臺北市"}})
    expect(page.locator('#extra [data-role="message"]')).to_have_text("初始地址無效")
    assert page.evaluate("window.events") == [{"zipCode": "", "city": "", "district": ""}]


def test_component_keeps_error_when_parent_echoes_value(page: Page):
    """父頁面在 change 中把同一個值傳回來，不應清掉錯誤訊息；事後重設才清除。"""
    page.goto("/")
    empty = {"zipCode": "", "city": "", "district": ""}
    page.evaluate(MOUNT, {"records": [RECORD], "status": "ready", "value": empty, "echo": True})
    message = page.locator('#extra [data-role="message"]')
    page.locator('#extra [data-role="zip-input"]').fill("999")
    expect(message).to_have_text("查無對應地址")
    page.evaluate("value => window.extra.setProps({ value })", empty)
    expect(message).to_have_text("")
    assert page.evaluate("window.events.length") == 1


def test_component_optional_props(page: Page):
    """error 可省略；required 以星號與 required 屬性標示。"""
    page.goto("/")
    page.evaluate(MOUNT, {"records": [], "status": "error", "value": {}})
    expect(page.locator('#extra [data-role="load-error-box"]')).to_contain_text(LOAD_ERROR)
    expect(page.locator('#extra [data-role="required-mark"]').first).to_be_hidden()
    expect(page.locator('#picker-a [data-role="required-mark"]').first).to_be_visible()
    expect(page.locator('#picker-a [data-role="zip-input"]')).to_have_attribute("required", "")
