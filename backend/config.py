"""
Конфигурация приложения
"""
import os
import logging
import sys
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

# URL сайтов конкурентов для автоматического парсинга (Selenium)
DEFAULT_COMPETITOR_URLS = [
    "https://www.sap.com/products/erp.html",
    "https://www.oracle.com/erp/",
    "https://dynamics.microsoft.com/",
    "https://www.ibm.com/consulting/enterprise-resource-planning",
    "https://www.infor.com/solutions/erp",
]


def load_competitor_urls() -> list[str]:
    """Список URL из .env (через запятую) или значения по умолчанию."""
    raw = os.getenv("COMPETITOR_URLS", "").strip()
    if raw:
        return [url.strip() for url in raw.split(",") if url.strip()]
    return list(DEFAULT_COMPETITOR_URLS)


# === Настройка логирования ===
def setup_logging():
    """Настройка логирования для всего приложения"""
    log_format = "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    # Основной логгер
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Уменьшаем логи от сторонних библиотек
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("WDM").setLevel(logging.WARNING)
    
    return logging.getLogger("competitor_monitor")

# Инициализация логгера
logger = setup_logging()


class Settings(BaseSettings):
    """Настройки приложения"""
    
    # OpenRouter (OpenAI-совместимый API)
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_vision_model: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # История
    history_file: str = "history.json"
    max_history_items: int = 10
    
    # Парсер (Selenium + Chrome)
    chrome_binary_path: str = os.getenv("CHROME_BINARY_PATH", "")
    parser_timeout: int = int(os.getenv("PARSER_TIMEOUT", "30"))
    parser_page_wait: int = int(os.getenv("PARSER_PAGE_WAIT", "3"))
    parser_delay_between_urls: int = int(os.getenv("PARSER_DELAY_BETWEEN_URLS", "2"))
    parser_user_agent: str = os.getenv(
        "PARSER_USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    )
    competitor_urls: list[str] = load_competitor_urls()

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

