"""
Главный файл приложения FastAPI.
Запускает веб-сервер и обрабатывает webhook запросы от Telegram.
"""
import logging
from fastapi import FastAPI, Request
from aiogram.types import Update

from app.bot import bot, dp
from app.config import WEBHOOK_URL, logger, RUN_EXPERIMENT
from experiments.runner import run_experiment
import asyncio

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Создание FastAPI приложения
app = FastAPI(
    title="Telegram ChatGPT Bot for Technical Economic Analysis",
    description="Интеллектуальный агент для технико-экономического анализа текста",
    version="1.0.0"
)

@app.on_event("startup")
async def on_startup():
    """
    Действия при запуске приложения:
    - Установка webhook для Telegram
    - Запуск эксперимента (если включено)
    """
    logger.info("🚀 Запуск приложения...")
    
    # Устанавливаем webhook
    webhook_info = await bot.get_webhook_info()
    if webhook_info.url != WEBHOOK_URL:
        logger.info(f"🔄 Установка webhook на {WEBHOOK_URL}")
        await bot.set_webhook(
            WEBHOOK_URL,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=True
        )
    else:
        logger.info("✅ Webhook уже установлен")
    
    # Запускаем эксперимент, если нужно
    if RUN_EXPERIMENT:
        logger.info("🧪 Запуск режима эксперимента...")
        asyncio.create_task(run_experiment())
    
    logger.info("✅ Приложение успешно запущено")

@app.on_event("shutdown")
async def on_shutdown():
    """
    Действия при остановке приложения:
    - Удаление webhook
    - Закрытие сессии бота
    """
    logger.info("🛑 Остановка приложения...")
    
    # Удаляем webhook
    await bot.delete_webhook(drop_pending_updates=True)
    
    # Закрываем сессию
    await bot.session.close()
    
    logger.info("✅ Приложение остановлено")

@app.post("/webhook")
async def telegram_webhook(request: Request) -> dict:
    """
    Эндпоинт для приема webhook от Telegram
    """
    try:
        # Получаем данные от Telegram
        data = await request.json()
        logger.debug(f"Получен update: {data.get('update_id')}")
        
        # Создаем объект Update
        update = Update.model_validate(data)
        
        # Передаем update диспетчеру
        await dp.feed_update(bot, update)
        
    except Exception as e:
        logger.error(f"❌ Ошибка при обработке webhook: {e}", exc_info=True)
    
    # Всегда возвращаем ok, чтобы Telegram не повторял запрос
    return {"ok": True}

@app.get("/")
async def root() -> dict:
    """
    Корневой эндпоинт
    """
    return {
        "message": "Telegram ChatGPT Bot for Technical Economic Analysis",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check() -> dict:
    """
    Эндпоинт для проверки здоровья сервиса
    """
    return {
        "status": "healthy",
        "webhook": WEBHOOK_URL,
        "model": "active",
        "bot_running": True
    }

@app.get("/info")
async def info() -> dict:
    """
    Информация о приложении
    """
    from app.config import DEFAULT_LLM_CLIENT, MAX_FILE_SIZE_MB
    
    # Получаем информацию о модели, если доступно
    model_info = {}
    try:
        from app.services.llm_client import llm_client
        if llm_client:
            model_info = llm_client.get_model_info()
    except:
        pass
    
    return {
        "name": "Intelligent Agent for Technical Economic Analysis",
        "version": "1.0.0",
        "default_model": DEFAULT_LLM_CLIENT,
        "max_file_size_mb": MAX_FILE_SIZE_MB,
        "supported_formats": ['.pdf', '.docx', '.xlsx', '.txt', '.jpg', '.png'],
        "model_info": model_info
    }