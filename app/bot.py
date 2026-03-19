"""
Инициализация бота и диспетчера.
Настройка роутеров и middleware.
"""
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import BOT_TOKEN, logger
from app.handlers.common import router as common_router
from app.handlers.text_handlers import router as text_router
from app.handlers.file_handlers import router as file_router
from app.handlers.callbacks import router as callbacks_router

# Инициализация бота с настройками по умолчанию
bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

# Хранилище состояний (в памяти, для продакшена лучше использовать Redis)
storage = MemoryStorage()

# Инициализация диспетчера
dp = Dispatcher(storage=storage)

# Подключаем все роутеры
dp.include_router(common_router)      # Общие команды (/start, /help)
dp.include_router(callbacks_router)   # Обработка inline кнопок
dp.include_router(text_router)         # Текстовые сообщения
dp.include_router(file_router)         # Файлы и документы

logger.info("✅ Бот и диспетчер инициализированы")