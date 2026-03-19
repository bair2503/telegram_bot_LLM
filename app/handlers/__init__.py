"""
Пакет с обработчиками команд и сообщений бота
"""
from app.handlers.common import router as common_router
from app.handlers.text_handlers import router as text_router
from app.handlers.file_handlers import router as file_router
from app.handlers.callbacks import router as callbacks_router

__all__ = ['common_router', 'text_router', 'file_router', 'callbacks_router']