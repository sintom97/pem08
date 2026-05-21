# Мониторинг конкурентов — мультимодальный AI-ассистент

Учебный проект **PEm08** (мультимодальное приложение): MVP для анализа конкурентов на рынке **корпоративных ERP-решений** с помощью текста, изображений и автоматического парсинга сайтов.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![OpenRouter](https://img.shields.io/badge/OpenRouter-API-purple.svg)
![PyQt6](https://img.shields.io/badge/Desktop-PyQt6-orange.svg)

## Кейс проекта

**Задача:** помочь продуктовой команде быстро оценивать позиционирование крупных игроков ERP-рынка (SAP, Oracle, Microsoft Dynamics, IBM, Infor) и отдельных лендингов конкурентов.

**Решение:**

1. **Текст** — анализ описаний продуктов, офферов и рекламных материалов (сильные/слабые стороны, УТП, рекомендации).
2. **Изображения** — разбор баннеров, скриншотов сайтов и упаковки (маркетинговые инсайты, оценка визуального стиля).
3. **Парсинг сайтов (Selenium + Chrome)** — headless-сбор `title`, `H1`, абзаца, цен, функций, CTA и скриншота; затем AI-анализ через Vision API.
4. **Массовый парсинг** — обход списка URL конкурентов из `config.py` / `.env`.
5. **Desktop (PyQt6)** — тот же функционал в нативном приложении, собирается через PyInstaller.

**Стек:** FastAPI, OpenRouter (OpenAI-совместимый API), Selenium, PyQt6, PyInstaller.

## Возможности

| Модуль | Описание |
|--------|----------|
| Веб-UI | `frontend/` — тёмная тема, анализ текста/изображений, парсинг URL, история |
| REST API | Swagger: `/docs` |
| AI | `openai/gpt-4o-mini` через [OpenRouter](https://openrouter.ai/) |
| Парсер | Selenium + ChromeDriver Manager, список URL в `backend/config.py` |
| Desktop | `desktop/` — PyQt6 + `build.py` → `CompetitorMonitor` (.app / .exe) |

## Быстрый старт

### 1. Клонирование и зависимости

```bash
git clone https://github.com/sintom97/pem08.git
cd pem08

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Переменные окружения

Скопируйте шаблон и укажите ключ OpenRouter:

```bash
cp env.example.txt .env
```

```env
OPENROUTER_API_KEY=your_key_here
OPENAI_MODEL=openai/gpt-4o-mini
OPENAI_VISION_MODEL=openai/gpt-4o-mini

# Опционально: URL конкурентов через запятую
# COMPETITOR_URLS=https://www.sap.com/products/erp.html,https://www.oracle.com/erp/
PARSER_TIMEOUT=30
```

> Файл `.env` в `.gitignore` — секреты не попадают в репозиторий.

### 3. Запуск backend

```bash
uvicorn run:app --reload
```

- Приложение: http://localhost:8000  
- Документация API: http://localhost:8000/docs  

### 4. Desktop (опционально)

```bash
# Терминал 1 — backend (см. выше)
# Терминал 2:
cd desktop
pip install -r requirements.txt
python main.py
# Сборка: python build.py  →  dist/CompetitorMonitor.app (macOS) или .exe (Windows)
```

**Требования для парсинга:** установленный Google Chrome.

## API (основное)

| Метод | Эндпоинт | Назначение |
|-------|----------|------------|
| POST | `/analyze_text` | Анализ текста конкурента |
| POST | `/analyze_image` | Анализ изображения (multipart) |
| POST | `/parse_demo` | Парсинг одного URL + AI-анализ |
| POST | `/parse_competitors` | Автопарсинг всех URL из config |
| GET | `/history` | Последние 10 запросов |
| DELETE | `/history` | Очистка истории |
| GET | `/health` | Проверка сервиса |

Подробнее: [docs.md](docs.md)

## Структура проекта

```
pem08/
├── backend/
│   ├── main.py                 # FastAPI
│   ├── config.py               # URL конкурентов, OpenRouter, парсер
│   ├── models/schemas.py
│   └── services/
│       ├── openai_service.py   # OpenRouter + Vision
│       ├── parser_service.py   # Selenium
│       └── history_service.py
├── frontend/                   # Веб-интерфейс
├── desktop/                    # PyQt6 + build.py
├── run.py                      # Точка входа uvicorn
├── requirements.txt
├── env.example.txt
└── docs.md
```

## URL конкурентов (по умолчанию)

В `backend/config.py` заданы сайты ERP-вендоров:

- SAP, Oracle, Microsoft Dynamics, IBM, Infor  

Список можно переопределить в `.env` (`COMPETITOR_URLS`).

## Обратная связь

Репозиторий **публичный** — можно просматривать код, форкать и оставлять комментарии:

- [Issues](https://github.com/sintom97/pem08/issues) — вопросы и предложения  
- [Discussions](https://github.com/sintom97/pem08/discussions) — разбор кейса (если включены в настройках репозитория)

## Лицензия

MIT License
