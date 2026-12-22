import socket
import threading
import time

import pytest
import uvicorn
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from app.main import app


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def live_server():
    port = _free_port()
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.started
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)


def test_connected_dashboard_login_and_backend_hydration(live_server):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1440,1000")
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 15)
    try:
        driver.get(live_server)
        token = wait.until(lambda browser: browser.find_element(By.ID, "token"))
        assert driver.title == "Sign in · TheBreakPoint Property Desk"
        token.send_keys("test-admin-token")
        driver.find_element(By.CSS_SELECTOR, "#login-form button").click()

        mode = wait.until(
            lambda browser: browser.find_element(By.CSS_SELECTOR, ".demo-pill")
        )
        assert mode.text == "CONNECTED WORKSPACE"
        assert "aster-living" in driver.find_element(By.CSS_SELECTOR, ".workspace-switch").text
        assert "Authenticated backend" in driver.find_element(By.CSS_SELECTOR, ".footer").text
        severe = [entry for entry in driver.get_log("browser") if entry["level"] == "SEVERE"]
        assert severe == []
    finally:
        driver.quit()
