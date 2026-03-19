"""
Вспомогательные функции
"""
import re
from typing import List, Optional
from datetime import timedelta


def format_number(num: float, decimals: int = 2) -> str:
    """
    Форматирование числа с разделителями
    
    Args:
        num: Число
        decimals: Количество знаков после запятой
    
    Returns:
        Отформатированная строка
    """
    if num is None:
        return "N/A"
    
    if abs(num) >= 1_000_000:
        return f"{num/1_000_000:.{decimals}f}M"
    elif abs(num) >= 1_000:
        return f"{num/1_000:.{decimals}f}K"
    else:
        return f"{num:.{decimals}f}"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Обрезание текста до указанной длины
    
    Args:
        text: Исходный текст
        max_length: Максимальная длина
        suffix: Суффикс для обрезанного текста
    
    Returns:
        Обрезанный текст
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """
    Безопасное деление
    
    Args:
        a: Числитель
        b: Знаменатель
        default: Значение по умолчанию при делении на ноль
    
    Returns:
        Результат деления
    """
    if b == 0:
        return default
    return a / b


def format_duration(seconds: float) -> str:
    """
    Форматирование длительности
    
    Args:
        seconds: Количество секунд
    
    Returns:
        Отформатированная строка
    """
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.2f}с"
    else:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}м {secs}с"


def extract_numbers(text: str) -> List[float]:
    """
    Извлечение чисел из текста
    
    Args:
        text: Исходный текст
    
    Returns:
        Список чисел
    """
    # Ищем числа с возможными разделителями
    pattern = r'-?\d+[.,]?\d*'
    matches = re.findall(pattern, text)
    
    numbers = []
    for match in matches:
        # Заменяем запятую на точку
        match = match.replace(',', '.')
        try:
            numbers.append(float(match))
        except ValueError:
            continue
    
    return numbers


def clean_text(text: str) -> str:
    """
    Очистка текста от лишних пробелов и символов
    
    Args:
        text: Исходный текст
    
    Returns:
        Очищенный текст
    """
    # Заменяем множественные пробелы на один
    text = re.sub(r'\s+', ' ', text)
    
    # Удаляем пробелы в начале и конце
    text = text.strip()
    
    # Удаляем странные символы
    text = re.sub(r'[^\w\s.,!?;:()\[\]{}\-–—$€%]', '', text)
    
    return text


def estimate_tokens(text: str) -> int:
    """
    Примерная оценка количества токенов в тексте
    
    Args:
        text: Текст
    
    Returns:
        Примерное количество токенов
    """
    # Грубая оценка: 1 токен ≈ 4 символа для английского
    # Для смешанного языка можно использовать другой коэффициент
    return len(text) // 4