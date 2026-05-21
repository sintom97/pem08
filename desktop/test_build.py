"""
Проверка собранного desktop-приложения: API-клиент + health backend.
Запуск: python test_build.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from api_client import APIClient


def main():
    client = APIClient()
    print("Проверка backend:", client.base_url)

    if not client.check_health():
        print("FAIL: backend недоступен. Запустите: cd .. && python run.py")
        sys.exit(1)
    print("OK: /health")

    history = client.get_history()
    if "items" in history or history.get("success") is not False:
        print(f"OK: /history — записей: {history.get('total', len(history.get('items', [])))}")
    else:
        print("WARN: /history:", history.get("error", history))

    print("\nСобранное приложение готово к работе с backend.")


if __name__ == "__main__":
    main()
