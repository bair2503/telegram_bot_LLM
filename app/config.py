"""
Конфигурационный файл приложения.
Загружает переменные окружения и предоставляет настройки для всех модулей.
"""
import os
import logging
from dotenv import load_dotenv
from pathlib import Path

# Загружаем переменные окружения из .env файла
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# === Telegram Bot Configuration ===
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise Exception("❌ BOT_TOKEN не задан! Проверьте .env файл")

WEBHOOK_URL = os.getenv("WEBHOOK_URL")
if not WEBHOOK_URL:
    raise Exception("❌ WEBHOOK_URL не задан! Проверьте .env файл")

# === API Keys for LLM Models ===
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
GROK_API_KEY = os.getenv("GROK_API_KEY")

# Проверяем наличие хотя бы одного API ключа
if not any([OPENAI_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY]):
    logger.warning("⚠️ Не задан ни один API ключ! Бот будет работать в ограниченном режиме.")

# === Model Selection ===
# Какая модель используется по умолчанию (openai/deepseek/grok)
DEFAULT_LLM_CLIENT = os.getenv("DEFAULT_LLM_CLIENT", "openai")

# === File Processing Configuration ===
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 50))  # Максимальный размер файла в МБ
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
SUPPORTED_FILE_EXTENSIONS = ['.pdf', '.docx', '.doc', '.xlsx', '.xls', '.txt', '.csv', '.jpg', '.jpeg', '.png']

# === Paths ===
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
TEMP_DIR = DATA_DIR / "temp"

# Создаем необходимые директории
for directory in [DATA_DIR, LOGS_DIR, TEMP_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# === Experiment Configuration ===
RUN_EXPERIMENT = os.getenv("RUN_EXPERIMENT", "false").lower() == "true"
EXPERIMENT_RESULTS_DIR = DATA_DIR / "experiment_results"
EXPERIMENT_RESULTS_DIR.mkdir(exist_ok=True)

# === Logging Configuration ===
LOG_FILE = LOGS_DIR / "bot.log"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Настройка файлового логирования
file_handler = logging.FileHandler(LOG_FILE)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logger.addHandler(file_handler)

logger.info(f"✅ Конфигурация загружена. Режим: {DEFAULT_LLM_CLIENT}, Макс. размер файла: {MAX_FILE_SIZE_MB}МБ")