"""
Абстрактный клиент для работы с различными LLM моделями
Поддерживает: OpenAI (GPT), DeepSeek, Grok (xAI)
"""
from abc import ABC, abstractmethod
import time
import os
from typing import Dict, Any, Optional, List
import logging

# Импортируем конфигурацию
from app.config import (
    OPENAI_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY,
    DEFAULT_LLM_CLIENT, logger
)

# Попытка импорта библиотек для разных API
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None
    logger.warning("OpenAI library not installed")

try:
    import httpx
except ImportError:
    httpx = None
    logger.warning("httpx library not installed")


class BaseLLMClient(ABC):
    """
    Базовый абстрактный класс для всех LLM клиентов
    Определяет единый интерфейс для работы с разными моделями
    """
    
    @abstractmethod
    async def ask(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> Dict[str, Any]:
        """
        Отправка запроса к модели и получение ответа с метриками
        
        Args:
            messages: Список сообщений в формате [{"role": "user", "content": "..."}]
            temperature: Температура генерации (0.0 - 1.0)
        
        Returns:
            Словарь с полями:
            - content: str (текст ответа)
            - latency: float (время ответа в секундах)
            - input_tokens: int (опционально)
            - output_tokens: int (опционально)
            - cost: float (опционально)
            - model: str (название модели)
            - error: str (опционально, если была ошибка)
        """
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """
        Получение информации о модели
        
        Returns:
            Словарь с информацией о модели
        """
        pass


class OpenAIClient(BaseLLMClient):
    """
    Клиент для OpenAI GPT моделей
    Поддерживает: gpt-4, gpt-4-turbo, gpt-4o-mini, gpt-3.5-turbo
    """
    
    # Цены в долларах за 1M токенов (актуальны на начало 2026)
    PRICING = {
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
        "gpt-4-turbo": {"input": 10.00, "output": 30.00},
        "gpt-4": {"input": 30.00, "output": 60.00},
        "gpt-3.5-turbo": {"input": 0.50, "output": 1.50}
    }
    
    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini"):
        """
        Инициализация клиента OpenAI
        
        Args:
            api_key: API ключ OpenAI (если None, берется из config)
            model: Название модели
        """
        self.api_key = api_key or OPENAI_API_KEY
        if not self.api_key:
            raise ValueError("OpenAI API ключ не предоставлен")
        
        self.model = model
        self.client = OpenAI(api_key=self.api_key)
        
        # Устанавливаем цены для модели
        pricing = self.PRICING.get(model, self.PRICING["gpt-4o-mini"])
        self.price_input = pricing["input"]
        self.price_output = pricing["output"]
        
        logger.info(f"✅ Инициализирован OpenAI клиент с моделью {model}")
    
    async def ask(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> Dict[str, Any]:
        """
        Отправка запроса к OpenAI API
        """
        start_time = time.time()
        
        try:
            # Для асинхронности используем синхронный вызов в потоке
            # В продакшене лучше использовать асинхронный клиент OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=1000,
                temperature=temperature
            )
            
            latency = time.time() - start_time
            
            # Получаем информацию о токенах
            input_tokens = response.usage.prompt_tokens if response.usage else None
            output_tokens = response.usage.completion_tokens if response.usage else None
            
            # Расчет стоимости
            cost = None
            if input_tokens and output_tokens:
                cost = (input_tokens / 1_000_000 * self.price_input) + \
                       (output_tokens / 1_000_000 * self.price_output)
            
            return {
                "content": response.choices[0].message.content,
                "latency": latency,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost,
                "model": self.model,
                "provider": "OpenAI"
            }
            
        except Exception as e:
            latency = time.time() - start_time
            logger.error(f"OpenAI API ошибка: {e}")
            
            return {
                "content": f"Извините, произошла ошибка при обращении к OpenAI: {str(e)}",
                "latency": latency,
                "input_tokens": None,
                "output_tokens": None,
                "cost": None,
                "error": str(e),
                "model": self.model,
                "provider": "OpenAI"
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Информация о модели OpenAI
        """
        return {
            "provider": "OpenAI",
            "model": self.model,
            "type": "proprietary",
            "context_window": 128000 if "gpt-4" in self.model else 16000,
            "pricing": f"Input: ${self.price_input}/1M, Output: ${self.price_output}/1M",
            "capabilities": [
                "Высокое качество генерации",
                "Поддержка функций",
                "Мультиязычность",
                "Low latency"
            ]
        }


class DeepSeekClient(BaseLLMClient):
    """
    Клиент для DeepSeek API
    DeepSeek использует API, совместимый с OpenAI
    """
    
    PRICING = {
        "deepseek-chat": {"input": 0.14, "output": 0.28},
        "deepseek-coder": {"input": 0.14, "output": 0.28}
    }
    
    def __init__(self, api_key: str = None, model: str = "deepseek-chat"):
        """
        Инициализация клиента DeepSeek
        """
        self.api_key = api_key or DEEPSEEK_API_KEY
        if not self.api_key:
            raise ValueError("DeepSeek API ключ не предоставлен")
        
        self.model = model
        self.client = OpenAI(
            api_key=self.api_key,
            base_url="https://api.deepseek.com"
        )
        
        pricing = self.PRICING.get(model, self.PRICING["deepseek-chat"])
        self.price_input = pricing["input"]
        self.price_output = pricing["output"]
        
        logger.info(f"✅ Инициализирован DeepSeek клиент с моделью {model}")
    
    async def ask(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> Dict[str, Any]:
        """
        Отправка запроса к DeepSeek API
        """
        start_time = time.time()
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=1000,
                temperature=temperature
            )
            
            latency = time.time() - start_time
            
            input_tokens = response.usage.prompt_tokens if response.usage else None
            output_tokens = response.usage.completion_tokens if response.usage else None
            
            cost = None
            if input_tokens and output_tokens:
                cost = (input_tokens / 1_000_000 * self.price_input) + \
                       (output_tokens / 1_000_000 * self.price_output)
            
            return {
                "content": response.choices[0].message.content,
                "latency": latency,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost,
                "model": self.model,
                "provider": "DeepSeek"
            }
            
        except Exception as e:
            latency = time.time() - start_time
            logger.error(f"DeepSeek API ошибка: {e}")
            
            return {
                "content": f"Извините, произошла ошибка при обращении к DeepSeek: {str(e)}",
                "latency": latency,
                "input_tokens": None,
                "output_tokens": None,
                "cost": None,
                "error": str(e),
                "model": self.model,
                "provider": "DeepSeek"
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Информация о модели DeepSeek
        """
        return {
            "provider": "DeepSeek",
            "model": self.model,
            "type": "open-source",
            "context_window": 128000,
            "pricing": f"Input: ${self.price_input}/1M, Output: ${self.price_output}/1M",
            "capabilities": [
                "Открытые веса",
                "Низкая стоимость",
                "Хорошее качество",
                "Можно развернуть локально"
            ]
        }


class GrokClient(BaseLLMClient):
    """
    Клиент для Grok (xAI) API
    """
    
    PRICING = {
        "grok-1": {"input": 0.30, "output": 0.60},
        "grok-1-mini": {"input": 0.15, "output": 0.30}
    }
    
    def __init__(self, api_key: str = None, model: str = "grok-1"):
        """
        Инициализация клиента Grok
        """
        self.api_key = api_key or GROK_API_KEY
        if not self.api_key:
            raise ValueError("Grok API ключ не предоставлен")
        
        self.model = model
        self.base_url = "https://api.x.ai/v1/chat/completions"
        
        pricing = self.PRICING.get(model, self.PRICING["grok-1"])
        self.price_input = pricing["input"]
        self.price_output = pricing["output"]
        
        logger.info(f"✅ Инициализирован Grok клиент с моделью {model}")
    
    async def ask(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> Dict[str, Any]:
        """
        Отправка запроса к Grok API
        """
        start_time = time.time()
        
        try:
            if not httpx:
                raise ImportError("httpx library is required for Grok client")
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": self.model,
                "messages": messages,
                "max_tokens": 1000,
                "temperature": temperature
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    json=data,
                    timeout=30.0
                )
                
                if response.status_code != 200:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
                
                result = response.json()
            
            latency = time.time() - start_time
            
            # Извлекаем данные из ответа
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            usage = result.get("usage", {})
            input_tokens = usage.get("prompt_tokens")
            output_tokens = usage.get("completion_tokens")
            
            cost = None
            if input_tokens and output_tokens:
                cost = (input_tokens / 1_000_000 * self.price_input) + \
                       (output_tokens / 1_000_000 * self.price_output)
            
            return {
                "content": content,
                "latency": latency,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost,
                "model": self.model,
                "provider": "Grok"
            }
            
        except Exception as e:
            latency = time.time() - start_time
            logger.error(f"Grok API ошибка: {e}")
            
            return {
                "content": f"Извините, произошла ошибка при обращении к Grok: {str(e)}",
                "latency": latency,
                "input_tokens": None,
                "output_tokens": None,
                "cost": None,
                "error": str(e),
                "model": self.model,
                "provider": "Grok"
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Информация о модели Grok
        """
        return {
            "provider": "xAI",
            "model": self.model,
            "type": "proprietary",
            "context_window": 64000,
            "pricing": f"Input: ${self.price_input}/1M, Output: ${self.price_output}/1M",
            "capabilities": [
                "Реальное время",
                "Интеграция с X",
                "Нестандартный стиль",
                "Быстрые ответы"
            ]
        }


class LLMClientFactory:
    """
    Фабрика для создания клиентов LLM
    Позволяет легко переключаться между моделями
    """
    
    @staticmethod
    def create_client(client_type: str = None, **kwargs) -> BaseLLMClient:
        """
        Создает клиента указанного типа
        
        Args:
            client_type: Тип клиента ("openai", "deepseek", "grok")
            **kwargs: Дополнительные аргументы для клиента
        
        Returns:
            Экземпляр клиента
        """
        client_type = client_type or DEFAULT_LLM_CLIENT
        
        clients = {
            "openai": OpenAIClient,
            "deepseek": DeepSeekClient,
            "grok": GrokClient
        }
        
        if client_type not in clients:
            logger.warning(f"Неизвестный тип клиента: {client_type}. Используется openai")
            client_type = "openai"
        
        try:
            return clients[client_type](**kwargs)
        except ValueError as e:
            logger.error(f"Ошибка создания клиента {client_type}: {e}")
            # Fallback на OpenAI если есть ключ
            if OPENAI_API_KEY:
                logger.info("Fallback на OpenAI клиент")
                return OpenAIClient(**kwargs)
            else:
                raise


# Создаем глобальный экземпляр клиента для использования во всем приложении
try:
    llm_client = LLMClientFactory.create_client()
    logger.info(f"✅ Глобальный LLM клиент инициализирован: {llm_client.get_model_info()['provider']}")
except Exception as e:
    logger.error(f"❌ Не удалось инициализировать LLM клиент: {e}")
    llm_client = None