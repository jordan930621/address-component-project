import json
import subprocess
import time
import urllib.request
import pytest
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture(scope="session", autouse=True)
def live_server():
    """在背景自動啟動 FastAPI 伺服器供 Playwright 測試，結束後關閉"""
    proc = subprocess.Popen(
        ["uv", "run", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    for _ in range(30):
        try:
            urllib.request.urlopen(f"{BASE_URL}/api/address-data", timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    yield
    proc.terminate()
    proc.wait(timeout=5)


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
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("ready")
    expect(page.locator("#global-version")).to_have_text("sample-v1")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)
    expect(zip_a).to_be_enabled()
    expect(city_a).to_be_enabled()
    expect(dist_a).to_be_enabled()


def test_case_02_load_failure_and_invalid_data(page: Page):
    """案例 2：連線失敗、空資料或資料格式不正確"""
    page.route("**/api/address-data", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=json.dumps({"version": "sample-v1", "records": []}),
    ))
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("error")
    zip_a, city_a, dist_a, _, err_box, _ = get_picker_a(page)
    expect(err_box).to_contain_text("地址資料載入失敗，請重試")
    expect(zip_a).to_be_disabled()
    expect(city_a).to_be_disabled()
    expect(dist_a).to_be_disabled()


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
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("error")

    zip_a, _, _, _, err_box, retry_btn = get_picker_a(page)
    retry_btn.click()

    expect(page.locator("#global-status")).to_have_text("ready")
    expect(err_box).to_be_hidden()
    expect(zip_a).to_be_enabled()


def test_case_04_input_244(page: Page):
    """案例 4：輸入 244"""
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    city_a.select_option("臺北市")
    dist_a.select_option("松山區")
    expect(zip_a).to_have_value("105")
    expect(city_a).to_have_value("臺北市")
    expect(dist_a).to_have_value("松山區")


def test_case_07_clear_zip(page: Page):
    """案例 7：清空郵遞區號"""
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    zip_a.fill("999")
    expect(zip_a).to_have_value("999")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("查無對應地址")


def test_case_11_reselect_same_city(page: Page):
    """案例 11：重選相同的新北市"""
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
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
    page.goto(f"{BASE_URL}/?zipA=244&cityA=臺北市&districtA=松山區")
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)
    expect(zip_a).to_have_value("")
    expect(city_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("初始地址無效")

    # 2. 有效初始值（244／新北市／林口區）
    page.goto(f"{BASE_URL}/?zipA=244&cityA=新北市&districtA=林口區")
    expect(page.locator("#global-status")).to_have_text("ready")
    expect(zip_a).to_have_value("244")
    expect(city_a).to_have_value("新北市")
    expect(dist_a).to_have_value("林口區")
    expect(msg_a).to_have_text("")


def test_case_15_invalid_district_for_city(page: Page):
    """案例 15：收到無效行政區選擇"""
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, msg_a, _, _ = get_picker_a(page)

    city_a.select_option("臺北市")
    # 模擬收到不屬於臺北市的行政區「林口區」
    page.evaluate("window.__demoPickers.pickerA.selectDistrictProgrammatically('林口區')")
    expect(city_a).to_have_value("臺北市")
    expect(zip_a).to_have_value("")
    expect(dist_a).to_have_value("")
    expect(msg_a).to_have_text("請重新選擇行政區")


def test_case_16_two_forms_independent(page: Page):
    """案例 16：兩個表單互不影響"""
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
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
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("ready")
    zip_a, city_a, dist_a, _, _, _ = get_picker_a(page)

    # 測試 disabled
    page.locator("#btn-toggle-disabled-a").click()
    expect(zip_a).to_be_disabled()
    expect(city_a).to_be_disabled()
    expect(dist_a).to_be_disabled()
    expect(page.locator("#change-count-a")).to_have_text("0")

    # 還原 disabled，測試 readonly
    page.locator("#btn-toggle-disabled-a").click()
    page.locator("#btn-toggle-readonly-a").click()
    expect(zip_a).to_have_attribute("readonly", "")
    expect(city_a).to_be_disabled()
    expect(dist_a).to_be_disabled()
    expect(page.locator("#change-count-a")).to_have_text("0")


def test_case_19_parent_reset(page: Page):
    """案例 19：父頁面重設"""
    page.goto(BASE_URL)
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


def test_case_20_invalid_and_partial_emit_change(page: Page):
    """案例 20：錯誤與不完整輸入也通知父頁面"""
    page.goto(BASE_URL)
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
    attempt = {"count": 0}

    def handle_route(route):
        attempt["count"] += 1
        if attempt["count"] == 1:
            route.abort()
        else:
            route.continue_()

    page.route("**/api/address-data", handle_route)
    page.goto(BASE_URL)
    expect(page.locator("#global-status")).to_have_text("error")
    expect(page.locator("#request-count")).to_have_text("1")

    # 按重試
    _, _, _, _, _, retry_btn = get_picker_a(page)
    retry_btn.click()
    expect(page.locator("#global-status")).to_have_text("ready")
    expect(page.locator("#request-count")).to_have_text("2")

    # 切換應用內分頁不新增請求
    page.locator("#tab-about").click()
    page.locator("#tab-forms").click()
    expect(page.locator("#request-count")).to_have_text("2")

    # 重新整理瀏覽器再新增 1 次請求
    page.reload()
    expect(page.locator("#global-status")).to_have_text("ready")
    expect(page.locator("#request-count")).to_have_text("1")
    assert attempt["count"] == 3