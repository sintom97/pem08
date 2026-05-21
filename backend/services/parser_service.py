"""
Сервис для парсинга веб-страниц через Selenium Chrome.
Автоматический сбор данных с сайтов конкурентов (URL — в config.py / .env).
"""
import base64
import asyncio
import shutil
import time
import logging
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

from backend.config import settings

logger = logging.getLogger("competitor_monitor.parser")


class ParserService:
    """Парсинг веб-страниц конкурентов через headless Chrome."""

    def __init__(self):
        logger.info("=" * 50)
        logger.info("Инициализация Parser сервиса")
        logger.info(f"  Timeout: {settings.parser_timeout} сек")
        logger.info(f"  User-Agent: {settings.parser_user_agent[:50]}...")
        logger.info(f"  URL конкурентов ({len(settings.competitor_urls)}):")
        for url in settings.competitor_urls:
            logger.info(f"    - {url}")

        self.timeout = settings.parser_timeout
        self._executor = ThreadPoolExecutor(max_workers=2)

        logger.info("Parser сервис инициализирован ✓")
        logger.info("=" * 50)

    def _find_chrome_binary(self) -> Optional[str]:
        """Найти исполняемый файл Chrome (macOS / Linux / CHROME_BINARY_PATH)."""
        if settings.chrome_binary_path and Path(settings.chrome_binary_path).is_file():
            return settings.chrome_binary_path

        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
        for path in candidates:
            if Path(path).is_file():
                return str(path)
        return shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")

    def _create_driver(self) -> webdriver.Chrome:
        """Создать headless Chrome с ChromeDriver (webdriver-manager)."""
        logger.info("  🌐 Создание Chrome драйвера...")
        start_time = time.time()

        options = Options()
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"--user-agent={settings.parser_user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--ignore-certificate-errors")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        chrome_binary = self._find_chrome_binary()
        if chrome_binary:
            options.binary_location = chrome_binary
            logger.info(f"  Chrome: {chrome_binary}")
        else:
            logger.warning("  Chrome не найден — установите Google Chrome или задайте CHROME_BINARY_PATH")

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        logger.info(f"  ✓ Chrome драйвер создан за {time.time() - start_time:.2f} сек")
        return driver

    def _extract_competitor_data(self, driver: webdriver.Chrome) -> Dict[str, Any]:
        """Сбор маркетинговых данных с корпоративных/ERP-сайтов."""
        data: Dict[str, Any] = {
            "pricing_info": None,
            "features": [],
            "testimonials": [],
            "cta_text": None,
        }

        pricing_keywords = ("price", "pricing", "cost", "планы", "цены", "стоимость")
        for keyword in pricing_keywords:
            try:
                elements = driver.find_elements(
                    By.XPATH,
                    f"//a[contains(@href, '{keyword}') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{keyword}')]",
                )
                if elements and elements[0].text.strip():
                    data["pricing_info"] = elements[0].text.strip()[:200]
                    break
            except NoSuchElementException:
                continue

        for selector in (".features", ".capabilities", ".solutions", ".product-highlights", '[class*="feature"]'):
            try:
                items = driver.find_elements(By.CSS_SELECTOR, f"{selector} li, {selector} .item")
                features = [el.text.strip() for el in items[:5] if el.text and el.text.strip()]
                if features:
                    data["features"] = features
                    break
            except NoSuchElementException:
                continue

        for selector in (".testimonial", ".customer-review", ".client-say", '[class*="review"]'):
            try:
                items = driver.find_elements(By.CSS_SELECTOR, selector)
                quotes = [el.text.strip()[:200] for el in items[:2] if el.text and el.text.strip()]
                if quotes:
                    data["testimonials"] = quotes
                    break
            except NoSuchElementException:
                continue

        try:
            cta = driver.find_elements(By.CSS_SELECTOR, "a.button, button.cta, .btn-primary, .hero-cta")
            if cta and cta[0].text.strip():
                data["cta_text"] = cta[0].text.strip()[:100]
        except NoSuchElementException:
            pass

        return data

    @staticmethod
    def format_competitor_data(data: Optional[Dict[str, Any]]) -> str:
        """Текстовый контекст из собранных данных для AI-анализа."""
        if not data:
            return ""
        parts = []
        if data.get("pricing_info"):
            parts.append(f"Информация о ценах: {data['pricing_info']}")
        if data.get("features"):
            parts.append("Ключевые функции/возможности:\n- " + "\n- ".join(data["features"]))
        if data.get("testimonials"):
            parts.append("Отзывы клиентов:\n- " + "\n- ".join(data["testimonials"]))
        if data.get("cta_text"):
            parts.append(f"Призыв к действию (CTA): {data['cta_text']}")
        return "\n".join(parts)

    def _parse_sync(
        self, url: str
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[bytes], Optional[str], Optional[Dict[str, Any]]]:
        """Синхронный парсинг одного URL."""
        logger.info("=" * 50)
        logger.info(f"🔍 ПАРСИНГ САЙТА: {url}")

        driver = None
        total_start = time.time()

        try:
            driver = self._create_driver()
            driver.set_page_load_timeout(self.timeout)

            logger.info("  📄 Загрузка страницы...")
            page_start = time.time()
            driver.get(url)
            logger.info(f"  ✓ Страница загружена за {time.time() - page_start:.2f} сек")

            WebDriverWait(driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            time.sleep(settings.parser_page_wait)

            title = driver.title
            logger.info(f"  📌 Title: {(title or 'N/A')[:80]}...")

            h1 = None
            try:
                h1_el = driver.find_element(By.TAG_NAME, "h1")
                h1 = h1_el.text.strip() if h1_el.text else None
                logger.info(f"  📌 H1: {(h1 or 'N/A')[:80]}...")
            except NoSuchElementException:
                logger.debug("  H1 не найден")

            first_paragraph = None
            for p in driver.find_elements(By.TAG_NAME, "p"):
                text = (p.text or "").strip()
                if len(text) > 50:
                    first_paragraph = text[:500]
                    logger.info(f"  📌 Первый абзац: {first_paragraph[:80]}...")
                    break

            logger.info("  🔍 Извлечение данных конкурента...")
            competitor_data = self._extract_competitor_data(driver)
            if competitor_data.get("features"):
                logger.info(f"  📊 Функций: {len(competitor_data['features'])}")
            if competitor_data.get("pricing_info"):
                logger.info(f"  💰 Цены: {str(competitor_data['pricing_info'])[:50]}")

            screenshot_bytes = driver.get_screenshot_as_png()
            logger.info(f"  ✓ Скриншот: {len(screenshot_bytes) / 1024:.1f} KB")
            logger.info(f"  ✅ ПАРСИНГ ЗАВЕРШЁН за {time.time() - total_start:.2f} сек")
            logger.info("=" * 50)

            return title, h1, first_paragraph, screenshot_bytes, None, competitor_data

        except TimeoutException:
            logger.error(f"  ✗ TIMEOUT за {time.time() - total_start:.2f} сек")
            return None, None, None, None, "Превышено время ожидания загрузки страницы", None

        except WebDriverException as e:
            error_msg = str(e)
            logger.error(f"  ✗ WebDriver: {error_msg[:200]}")
            if "net::ERR_NAME_NOT_RESOLVED" in error_msg:
                msg = "Не удалось найти сайт по указанному адресу"
            elif "net::ERR_CONNECTION_REFUSED" in error_msg:
                msg = "Соединение отклонено сервером"
            elif "cannot find Chrome binary" in error_msg:
                msg = "Chrome не найден. Установите браузер или укажите CHROME_BINARY_PATH в .env"
            else:
                msg = f"Ошибка браузера: {error_msg[:200]}"
            return None, None, None, None, msg, None

        except Exception as e:
            logger.error(f"  ✗ Ошибка: {e}")
            return None, None, None, None, f"Ошибка при загрузке страницы: {str(e)[:200]}", None

        finally:
            if driver:
                try:
                    driver.quit()
                except Exception as e:
                    logger.warning(f"  Ошибка при закрытии драйвера: {e}")

    async def parse_url(
        self, url: str
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[bytes], Optional[str], Optional[Dict[str, Any]]]:
        """Асинхронный парсинг одного URL."""
        if not url.startswith(("http://", "https://")):
            original = url
            url = "https://" + url
            logger.info(f"  URL дополнен протоколом: {original} -> {url}")

        logger.info(f"🚀 Запуск парсинга: {url}")
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, self._parse_sync, url)

    def screenshot_to_base64(self, screenshot_bytes: bytes) -> str:
        return base64.b64encode(screenshot_bytes).decode("utf-8")

    async def parse_all_competitors(self) -> List[Dict[str, Any]]:
        """Автоматический обход всех URL из config.competitor_urls."""
        results: List[Dict[str, Any]] = []
        urls = settings.competitor_urls
        logger.info(f"🚀 Массовый парсинг: {len(urls)} сайтов из config")

        for i, url in enumerate(urls, 1):
            logger.info(f"--- [{i}/{len(urls)}] {url} ---")
            title, h1, paragraph, screenshot, error, data = await self.parse_url(url)
            results.append({
                "url": url,
                "title": title,
                "h1": h1,
                "first_paragraph": paragraph,
                "competitor_data": data,
                "scraped_context": self.format_competitor_data(data),
                "error": error,
                "has_screenshot": screenshot is not None,
            })
            if i < len(urls):
                await asyncio.sleep(settings.parser_delay_between_urls)

        ok = sum(1 for r in results if not r["error"])
        logger.info(f"✅ Массовый парсинг: успешно {ok}/{len(results)}")
        return results

    async def close(self):
        logger.info("Закрытие Parser сервиса...")
        self._executor.shutdown(wait=False)
        logger.info("Parser сервис закрыт ✓")


logger.info("Создание глобального экземпляра Parser сервиса...")
parser_service = ParserService()
