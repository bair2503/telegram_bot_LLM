"""
Модель для хранения результатов анализа
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import os
from pathlib import Path

from app.config import DATA_DIR, logger

# Директория для хранения результатов
RESULTS_DIR = DATA_DIR / "analysis_results"
RESULTS_DIR.mkdir(exist_ok=True)


class AnalysisResult:
    """
    Класс для хранения результатов анализа
    """
    
    def __init__(
        self,
        user_id: int,
        analysis_type: str,
        input_text: str,
        result_text: str,
        latency: float,
        tokens_in: Optional[int] = None,
        tokens_out: Optional[int] = None,
        cost: Optional[float] = None,
        file_info: Optional[Dict[str, Any]] = None
    ):
        self.user_id = user_id
        self.analysis_type = analysis_type
        self.input_text = input_text
        self.result_text = result_text
        self.latency = latency
        self.tokens_in = tokens_in
        self.tokens_out = tokens_out
        self.cost = cost
        self.file_info = file_info
        self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Конвертация в словарь для сохранения
        """
        return {
            'user_id': self.user_id,
            'analysis_type': self.analysis_type,
            'input_text': self.input_text[:500],  # Сохраняем только начало
            'result_text': self.result_text[:1000],  # Сохраняем только начало
            'latency': self.latency,
            'tokens_in': self.tokens_in,
            'tokens_out': self.tokens_out,
            'cost': self.cost,
            'file_info': self.file_info,
            'timestamp': self.timestamp.isoformat()
        }
    
    def save(self) -> Path:
        """
        Сохранение результата в файл
        """
        filename = f"user_{self.user_id}_{self.timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        filepath = RESULTS_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        
        logger.info(f"Результат анализа сохранен: {filepath}")
        return filepath


def save_analysis_result(
    user_id: int,
    analysis_type: str,
    input_text: str,
    result_text: str,
    latency: float,
    tokens_in: Optional[int] = None,
    tokens_out: Optional[int] = None,
    cost: Optional[float] = None,
    file_info: Optional[Dict[str, Any]] = None
) -> Path:
    """
    Сохранение результата анализа
    """
    result = AnalysisResult(
        user_id=user_id,
        analysis_type=analysis_type,
        input_text=input_text,
        result_text=result_text,
        latency=latency,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        cost=cost,
        file_info=file_info
    )
    
    return result.save()


def get_user_stats(user_id: int) -> Dict[str, Any]:
    """
    Получение статистики пользователя
    """
    stats = {
        'total_requests': 0,
        'total_files': 0,
        'total_latency': 0,
        'avg_latency': 0,
        'total_cost': 0,
        'analysis_types': {},
        'last_requests': []
    }
    
    # Ищем все файлы пользователя
    for filepath in RESULTS_DIR.glob(f"user_{user_id}_*.json"):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            stats['total_requests'] += 1
            
            if data.get('file_info'):
                stats['total_files'] += 1
            
            stats['total_latency'] += data.get('latency', 0)
            
            if data.get('cost'):
                stats['total_cost'] += data['cost']
            
            analysis_type = data.get('analysis_type', 'unknown')
            stats['analysis_types'][analysis_type] = stats['analysis_types'].get(analysis_type, 0) + 1
            
            # Сохраняем последние 5 запросов
            if len(stats['last_requests']) < 5:
                stats['last_requests'].append({
                    'type': analysis_type,
                    'timestamp': data.get('timestamp'),
                    'latency': data.get('latency')
                })
                
        except Exception as e:
            logger.error(f"Ошибка при чтении файла {filepath}: {e}")
    
    if stats['total_requests'] > 0:
        stats['avg_latency'] = stats['total_latency'] / stats['total_requests']
    
    return stats