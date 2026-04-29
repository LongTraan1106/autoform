from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import random
import unicodedata
import json

# ===== DATA =====
names = ["Nguyễn Văn An", "Trần Thị Bích", "Lê Văn Cường", "Phạm Thị Dung", "Hoàng Văn Đông", "Vũ Thị Hoa", "Phan Văn Hùng", "Đặng Thị Hương", "Bùi Văn Nam", "Đỗ Thị Lan", "Hồ Văn Minh", "Ngô Thị Mai", "Dương Văn Hải", "Lý Thị Ngọc", "Trịnh Văn Bình", "Lưu Thị Phương", "Mai Văn Quân", "Đào Thị Thu", "Hà Văn Thắng", "Trương Thị Tuyết", "Nguyễn Thị Kim", "Trần Văn Long", "Lê Thị Hạnh", "Phạm Văn Đức", "Hoàng Thị Yến", "Vũ Văn Thanh", "Phan Thị Thảo", "Đặng Văn Tuấn", "Bùi Thị Linh", "Đỗ Văn Việt", "Hồ Thị Quế", "Ngô Văn Khải", "Dương Thị Trang", "Lý Văn Tùng", "Trịnh Thị Oanh", "Lưu Văn Sơn", "Mai Thị Liên", "Đào Văn Hoàng", "Hà Thị Diệp", "Trương Văn Thái"]

majors = [
    "Công nghệ thông tin",
    "Khoa học dữ liệu",
    "Hệ thống thông tin",
    "Trí tuệ nhân tạo",
    "An toàn thông tin",
    "Kỹ thuật phần mềm",
    "Mạng máy tính",
    "Thương mại điện tử",
    "Khoa học máy tính",
]

FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSclkBBL45xBeUo_V3YzNPDNQLxXKQVfXHp6wS4lrRY8Wwym6A/viewform"

# ===== LOAD PREFILL PROFILES =====
try:
    with open("prefill.json", encoding="utf-8") as f:
        prefill_profiles = json.load(f)
    if not prefill_profiles:
        raise ValueError("prefill.json không có profile nào.")
except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
    raise SystemExit(f"Lỗi khi đọc prefill.json: {e}")

# ===== HELPER FUNCTION =====
def click_with_retry(driver, element, max_retries=3):
    """Click element với retry logic cho stale elements, dùng JS click làm fallback"""
    for attempt in range(max_retries):
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(0.3)
            element.click()
            return True
        except Exception as e:
            try:
                driver.execute_script("arguments[0].click();", element)
                return True
            except Exception:
                if attempt == max_retries - 1:
                    raise
                time.sleep(0.5)
    return False

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))

try:
    for person_name in names:
        profile = random.choice(prefill_profiles)
        driver.get(profile["url"])
        time.sleep(2)

        name_used = False

        while True:
            time.sleep(1.5)

            questions = driver.find_elements(By.XPATH, '//div[@role="listitem"]')

            for q in questions:
                try:
                    # ===== CHECK REQUIRED =====
                    required = q.find_elements(By.XPATH, './/*[contains(text(),"*")]')
                    if not required:
                        continue

                    label = q.text.lower()

                    # ===== TEXT INPUT =====
                    text_inputs = q.find_elements(By.XPATH, './/input[@type="text"]')
                    if text_inputs:
                        value = text_inputs[0].get_attribute("value")
                        if value:
                            continue  # tránh spam

                        if "tên" in label and not name_used:
                            text_inputs[0].send_keys(person_name)
                            name_used = True

                        elif "chuyên" in label:
                            text_inputs[0].send_keys(random.choice(majors))

                        else:
                            text_inputs[0].send_keys("Test")

                        continue

                    # ===== TEXTAREA =====
                    textareas = q.find_elements(By.XPATH, './/textarea')
                    if textareas:
                        value = textareas[0].get_attribute("value")
                        if not value:
                            textareas[0].send_keys("Test")
                        continue

                    # ===== RADIO =====
                    radios = q.find_elements(By.XPATH, './/*[@role="radio"]')
                    if radios:
                        # Kiểm tra xem đã select chưa
                        already_selected = False
                        for r in radios:
                            if r.get_attribute("aria-checked") == "true":
                                already_selected = True
                                break
                        
                        if not already_selected:
                            valid = []
                            for r in radios:
                                label_radio = r.get_attribute("aria-label")
                                if label_radio in ["7", "8", "9", "10"]:
                                    valid.append(r)

                            if valid:
                                random.choice(valid).click()
                            else:
                                random.choice(radios).click()  # Random thay vì luôn chọn đầu tiên

                        continue

                    # ===== CHECKBOX =====
                    checkboxes = q.find_elements(By.XPATH, './/*[@role="checkbox"]')
                    if checkboxes:
                        # Kiểm tra xem đã check chưa
                        already_checked = checkboxes[0].get_attribute("aria-checked") == "true"
                        if not already_checked:
                            checkboxes[0].click()
                        continue

                    # ===== DROPDOWN =====
                    dropdowns = q.find_elements(By.XPATH, './/*[@role="listbox"]')
                    if dropdowns:
                        # Skip nếu đã được chọn từ prefill
                        if dropdowns[0].text.strip():
                            continue

                        click_with_retry(driver, dropdowns[0])
                        time.sleep(1)

                        # Tìm options chỉ trong dropdown vừa click, không phải toàn trang
                        options = q.find_elements(By.XPATH, './/*[@role="option"]')
                        if options:
                            random.choice(options).click()

                        continue

                except Exception as e:
                    print("Lỗi:", e)

            # ===== NEXT / SUBMIT =====
            time.sleep(1)

            clicked = False
            is_submit = False

            # Google Forms dùng div[role="button"] chứ không phải <button> tag
            # Tìm tất cả các nút có thể là Next/Submit
            all_buttons = driver.find_elements(By.XPATH, '//*[@role="button"]')
            print(f"Tìm thấy {len(all_buttons)} buttons trên trang")

            submit_btn = None
            next_btn = None

            for btn in all_buttons:
                # Normalize về NFC để tránh lỗi encoding tiếng Việt từ trình duyệt
                btn_text = unicodedata.normalize('NFC', btn.text.strip().lower())
                if btn_text:
                    print(f"  Button: '{btn.text.strip()}'")

                if unicodedata.normalize('NFC', "gửi") in btn_text or "submit" in btn_text:
                    submit_btn = btn
                elif unicodedata.normalize('NFC', "tiếp") in btn_text or "next" in btn_text:
                    next_btn = btn

            # Ưu tiên click Submit/Gửi, nếu không thì click Next/Tiếp
            target_btn = submit_btn or next_btn

            if target_btn:
                saved_text = target_btn.text.strip()
                try:
                    click_with_retry(driver, target_btn)
                    print(f"Clicked: '{saved_text}'")
                    time.sleep(2)
                    clicked = True

                    if submit_btn:
                        is_submit = True
                        print(f"Đã submit: {person_name}")
                except Exception as e:
                    print(f"Lỗi khi click button '{saved_text}': {e}")

            if clicked:
                if is_submit:
                    break
                else:
                    continue
            else:
                print("Không tìm thấy nút Next/Submit - dừng vòng lặp")
                break

    time.sleep(2)   

finally:
    driver.quit()