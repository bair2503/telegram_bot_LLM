"""
Сбор метрик для сравнительного анализа LLM
"""
import time
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
import statistics

from app.config import EXPERIMENT_RESULTS_DIR, logger


class ExperimentMetrics:
    """Класс для сбора и сохранения метрик эксперимента"""
    
    def __init__(self, model_name: str, model_provider: str = None):
        """
        Инициализация сборщика метрик
        
        Args:
            model_name: Название модели
            model_provider: Провайдер модели (OpenAI, DeepSeek, Grok)
        """
        self.model_name = model_name
        self.model_provider = model_provider or "unknown"
        self.results = []
        self.start_time = datetime.now()
        
    def record_call(self, 
                   test_name: str, 
                   prompt: str, 
                   response: str,
                   latency: float, 
                   input_tokens: Optional[int] = None, 
                   output_tokens: Optional[int] = None,
                   cost: Optional[float] = None,
                   success: bool = True,
                   error: Optional[str] = None) -> Dict[str, Any]:
        """
        Запись результатов одного вызова к API
        
        Args:
            test_name: Название теста
            prompt: Отправленный промпт
            response: Полученный ответ
            latency: Время ответа в секундах
            input_tokens: Количество входных токенов
            output_tokens: Количество выходных токенов
            cost: Стоимость запроса в долларах
            success: Успешен ли запрос
            error: Сообщение об ошибке (если есть)
        
        Returns:
            Запись с метриками
        """
        record = {
            "timestamp": datetime.now().isoformat(),
            "model": self.model_name,
            "provider": self.model_provider,
            "test_name": test_name,
            "prompt_length": len(prompt),
            "response_length": len(response),
            "latency_seconds": latency,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": cost,
            "success": success,
            "error": error,
            "response_preview": response[:200] + "..." if len(response) > 200 else response
        }
        
        self.results.append(record)
        return record
    
    def save_to_file(self, filename: Optional[str] = None) -> Path:
        """
        Сохранение всех метрик в JSON файл
        
        Args:
            filename: Имя файла (если не указано, генерируется автоматически)
        
        Returns:
            Путь к сохраненному файлу
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_model_name = self.model_name.replace('/', '_').replace(' ', '_')
            filename = f"experiment_{safe_model_name}_{timestamp}.json"
        
        filepath = EXPERIMENT_RESULTS_DIR / filename
        
        # Вычисляем статистику
        stats = self.get_summary_stats()
        
        data = {
            "experiment_info": {
                "model": self.model_name,
                "provider": self.model_provider,
                "start_time": self.start_time.isoformat(),
                "end_time": datetime.now().isoformat(),
                "total_calls": len(self.results)
            },
            "summary_stats": stats,
            "detailed_results": self.results
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"✅ Результаты эксперимента сохранены в {filepath}")
        return filepath
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Получение сводной статистики
        
        Returns:
            Словарь со статистикой
        """
        if not self.results:
            return {}
        
        # Успешные запросы
        successful = [r for r in self.results if r.get("success", True)]
        
        if not successful:
            return {
                "total_calls": len(self.results),
                "successful_calls": 0,
                "failed_calls": len(self.results),
                "error_rate": 1.0
            }
        
        latencies = [r["latency_seconds"] for r in successful]
        tokens_input = [r["input_tokens"] for r in successful if r.get("input_tokens")]
        tokens_output = [r["output_tokens"] for r in successful if r.get("output_tokens")]
        costs = [r["cost_usd"] for r in successful if r.get("cost_usd")]
        
        # Группировка по тестам
        tests = {}
        for r in successful:
            test_name = r["test_name"]
            if test_name not in tests:
                tests[test_name] = []
            tests[test_name].append(r)
        
        test_stats = {}
        for test_name, results in tests.items():
            test_stats[test_name] = {
                "count": len(results),
                "avg_latency": statistics.mean([r["latency_seconds"] for r in results]),
                "avg_input_tokens": statistics.mean([r["input_tokens"] for r in results if r.get("input_tokens")]) if any(r.get("input_tokens") for r in results) else None,
                "avg_output_tokens": statistics.mean([r["output_tokens"] for r in results if r.get("output_tokens")]) if any(r.get("output_tokens") for r in results) else None,
                "avg_cost": statistics.mean([r["cost_usd"] for r in results if r.get("cost_usd")]) if any(r.get("cost_usd") for r in results) else None,
            }
        
        stats = {
            "total_calls": len(self.results),
            "successful_calls": len(successful),
            "failed_calls": len(self.results) - len(successful),
            "error_rate": (len(self.results) - len(successful)) / len(self.results) if self.results else 0,
            
            "avg_latency": statistics.mean(latencies),
            "median_latency": statistics.median(latencies),
            "min_latency": min(latencies),
            "max_latency": max(latencies),
            "std_latency": statistics.stdev(latencies) if len(latencies) > 1 else 0,
        }
        
        if tokens_input:
            stats.update({
                "total_input_tokens": sum(tokens_input),
                "avg_input_tokens": statistics.mean(tokens_input),
                "min_input_tokens": min(tokens_input),
                "max_input_tokens": max(tokens_input),
            })
        
        if tokens_output:
            stats.update({
                "total_output_tokens": sum(tokens_output),
                "avg_output_tokens": statistics.mean(tokens_output),
                "min_output_tokens": min(tokens_output),
                "max_output_tokens": max(tokens_output),
            })
        
        if costs:
            stats.update({
                "total_cost": sum(costs),
                "avg_cost": statistics.mean(costs),
                "min_cost": min(costs),
                "max_cost": max(costs),
            })
        
        stats["tests"] = test_stats
        
        return stats
    
    def print_summary(self) -> None:
        """Вывод сводной статистики в консоль"""
        stats = self.get_summary_stats()
        
        print(f"\n{'='*50}")
        print(f"📊 СТАТИСТИКА ЭКСПЕРИМЕНТА: {self.model_name}")
        print(f"{'='*50}")
        print(f"Всего запросов: {stats.get('total_calls', 0)}")
        print(f"Успешно: {stats.get('successful_calls', 0)}")
        print(f"Ошибок: {stats.get('failed_calls', 0)}")
        print(f"Средняя задержка: {stats.get('avg_latency', 0):.2f} сек")
        
        if 'total_input_tokens' in stats:
            print(f"Всего токенов (вход): {stats['total_input_tokens']}")
            print(f"Всего токенов (выход): {stats['total_output_tokens']}")
        
        if 'total_cost' in stats:
            print(f"Общая стоимость: ${stats['total_cost']:.4f}")
            print(f"Средняя стоимость: ${stats['avg_cost']:.6f}")
        
        if 'tests' in stats:
            print(f"\n📋 Результаты по тестам:")
            for test_name, test_stat in stats['tests'].items():
                print(f"  • {test_name}:")
                print(f"    - Задержка: {test_stat['avg_latency']:.2f} сек")
                if test_stat.get('avg_cost'):
                    print(f"    - Стоимость: ${test_stat['avg_cost']:.6f}")
        
        print(f"{'='*50}\n")