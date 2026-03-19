"""
Сервисы приложения
"""
from app.services.llm_client import llm_client, LLMClientFactory
from app.services.file_processor import FileProcessor
from app.services.prompts import PROMPT_TEMPLATES

__all__ = ['llm_client', 'LLMClientFactory', 'FileProcessor', 'PROMPT_TEMPLATES']