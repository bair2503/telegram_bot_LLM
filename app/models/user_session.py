"""
Модель сессии пользователя для хранения временных данных
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import threading
import time

# Словарь для хранения сессий пользователей
# В продакшене лучше использовать Redis
user_sessions: Dict[int, Dict[str, Any]] = {}

# Время жизни сессии (30 минут)
SESSION_TTL = 30 * 60


class UserSession:
    """
    Класс для работы с сессиями пользователей
    """
    
    @staticmethod
    def get(user_id: int) -> Dict[str, Any]:
        """
        Получение сессии пользователя
        """
        session = user_sessions.get(user_id, {})
        
        # Проверяем, не истекла ли сессия
        if session and 'last_activity' in session:
            last_activity = session['last_activity']
            if time.time() - last_activity > SESSION_TTL:
                # Сессия истекла, очищаем
                user_sessions[user_id] = {}
                return {}
        
        return session
    
    @staticmethod
    def set(user_id: int, data: Dict[str, Any]) -> None:
        """
        Установка данных сессии
        """
        session = user_sessions.get(user_id, {})
        session.update(data)
        session['last_activity'] = time.time()
        user_sessions[user_id] = session
    
    @staticmethod
    def update(user_id: int, **kwargs) -> None:
        """
        Обновление полей сессии
        """
        session = user_sessions.get(user_id, {})
        session.update(kwargs)
        session['last_activity'] = time.time()
        user_sessions[user_id] = session
    
    @staticmethod
    def clear(user_id: int) -> None:
        """
        Очистка сессии пользователя
        """
        if user_id in user_sessions:
            del user_sessions[user_id]
    
    @staticmethod
    def cleanup_expired() -> int:
        """
        Очистка истекших сессий
        Возвращает количество удаленных сессий
        """
        current_time = time.time()
        expired = []
        
        for user_id, session in user_sessions.items():
            last_activity = session.get('last_activity', 0)
            if current_time - last_activity > SESSION_TTL:
                expired.append(user_id)
        
        for user_id in expired:
            del user_sessions[user_id]
        
        return len(expired)