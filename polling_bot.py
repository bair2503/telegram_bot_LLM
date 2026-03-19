#!/usr/bin/env python
"""
Бот в режиме polling (не требует ngrok)
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher
from app.handlers.common import router as common_router
from app.handlers.text_handlers import router as text_router
from app.handlers.file_handlers import router as file_router
from app.handlers.callbacks import router as callbacks_router
from app.config import BOT_TOKEN

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def main():
    """Запуск бота в режиме polling"""
    print("🚀 Инициализация бота...")
    
    # Создаем бота и диспетчер
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    
    # Подключаем все роутеры
    dp.include_router(common_router)
    dp.include_router(callbacks_router)
    dp.include_router(text_router)
    dp.include_router(file_router)
    
    print("✅ Бот готов к работе!")
    print("📱 Отправьте команду /start в Telegram")
    print("🔄 Ожидание сообщений...\n")
    
    try:
        # Запускаем polling
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        await bot.session.close()
        print("👋 Бот остановлен")

if __name__ == "__main__":
    asyncio.run(main())