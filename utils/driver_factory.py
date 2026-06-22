import shutil
import tempfile
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service

from core.settings import settings

class DriverFactory:
    @staticmethod
    def _clean_runtime_cache():
        runtime_dir = Path(settings.PROJECT_DIR) / ".runtime"
        if runtime_dir.exists():
            shutil.rmtree(runtime_dir, ignore_errors=True)

    @staticmethod
    def get_driver(headless=True):
        DriverFactory._clean_runtime_cache()

        driver_path = settings.EDGE_DRIVER_PATH
        effective_headless = settings.FORCE_HEADLESS or headless

        options = Options()
        options.use_chromium = True

        project_dir = Path(settings.PROJECT_DIR)
        download_dir = project_dir / "storage"
        download_dir.mkdir(parents=True, exist_ok=True)

        prefs = {
            "download.default_directory": str(download_dir),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "profile.default_content_setting_values.notifications": 2,
            "profile.default_content_setting_values.geolocation": 2,
            "profile.default_content_setting_values.media_stream": 2,
            "profile.default_content_setting_values.clipboard": 2,
        }

        options.add_experimental_option("prefs", prefs)

        options.add_argument("--inprivate")
        options.add_argument("--disable-cache")
        options.add_argument("--disable-application-cache")
        options.add_argument("--disk-cache-size=1")
        options.add_argument("--disable-features=ClipboardUserActivationV2")

        # Keep browser profiles inside the project to avoid Task Scheduler permission issues.
        profile_root = Path(settings.PROJECT_DIR) / ".runtime" / "edge_profiles"
        profile_root.mkdir(parents=True, exist_ok=True)
        temp_dir = tempfile.mkdtemp(dir=str(profile_root))
        options.add_argument(f"--user-data-dir={temp_dir}")

        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-notifications")

        if effective_headless:
            options.add_argument("--headless=new")
            options.add_argument(
                f"--window-size={settings.HEADLESS_WINDOW_WIDTH},{settings.HEADLESS_WINDOW_HEIGHT}"
            )

        service = Service(executable_path=driver_path) if driver_path else Service()
        driver = webdriver.Edge(service=service, options=options)

        driver.execute_cdp_cmd("Network.clearBrowserCache", {})
        driver.execute_cdp_cmd("Network.clearBrowserCookies", {})
        driver.execute_cdp_cmd(
            "Page.setDownloadBehavior",
            {
                "behavior": "allow",
                "downloadPath": str(download_dir.resolve()),
            },
        )

        driver.implicitly_wait(10)
        if not effective_headless:
            driver.maximize_window()

        return driver

    @staticmethod
    def change_download_directory(driver, new_path):
        absolute_path = str(Path(new_path).resolve())

        driver.execute_cdp_cmd(
            "Page.setDownloadBehavior",
            {
                "behavior": "allow",
                "downloadPath": absolute_path,
            },
        )
        print(f"Diretorio de download alterado para: {absolute_path}")