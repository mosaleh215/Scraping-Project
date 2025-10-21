from flask import Flask, request, jsonify, Response
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from PIL import Image
from io import BytesIO
import base64
import time
import os
from utils.captcha_solver import predict_captcha

# ------------------------------
# CONFIG
# ------------------------------
CHROME_DRIVER_PATH = os.path.abspath("chromedriver.exe")
TARGET_URL = "your-webpage-url"

# ------------------------------
# FLASK APP
# ------------------------------
app = Flask(__name__)

def get_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(service=ChromeService(CHROME_DRIVER_PATH), options=options)

def fetch_visa_result(passport_number, nationality, visa_type, embassy):
    driver = get_driver()
    try:
        driver.get(TARGET_URL)
        time.sleep(2)

        driver.find_element(By.ID, "PassportNumber").send_keys(passport_number)
        Select(driver.find_element(By.ID, "Nationality")).select_by_visible_text(nationality)
        Select(driver.find_element(By.ID, "VisaType")).select_by_visible_text(visa_type)
        Select(driver.find_element(By.ID, "Embassy")).select_by_visible_text(embassy)

        # Handle CAPTCHA
        captcha_img = driver.find_element(By.ID, "CaptchaImage")
        src = captcha_img.get_attribute("src")

        if "data:image" in src:
            image_data = base64.b64decode(src.split(",")[1])
            image = Image.open(BytesIO(image_data))
        else:
            driver.save_screenshot("captcha_page.png")
            loc = captcha_img.location
            size = captcha_img.size
            image = Image.open("captcha_page.png").crop((
                int(loc["x"]),
                int(loc["y"]),
                int(loc["x"] + size["width"]),
                int(loc["y"] + size["height"])
            ))

        captcha_text = predict_captcha(image)
        driver.find_element(By.ID, "Captcha").send_keys(captcha_text)

        driver.find_element(By.ID, "btnSubmit").click()
        time.sleep(5)

        return driver.page_source
    finally:
        driver.quit()

@app.route('/api/get-visa-result', methods=['GET'])
def api_visa_lookup():
    passport = request.args.get("passport")
    nationality = request.args.get("nationality")
    visa_type = request.args.get("visa_type")
    issue_place = request.args.get("issue_place")

    if not all([passport, nationality, visa_type, issue_place]):
        return jsonify({"error": "Missing parameters"}), 400

    try:
        html = fetch_visa_result(passport, nationality, visa_type, issue_place)
        return Response(html, mimetype="text/html")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(port=5000, debug=True, use_reloader=False)
