"""
Запуск эксперимента для сравнительного анализа LLM
"""
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, List
import json
from pathlib import Path

from app.services.llm_client import LLMClientFactory
from app.config import (
    EXPERIMENT_RESULTS_DIR, logger,
    OPENAI_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY
)
from experiments.test_cases import TEST_CASES, PROMPT_TEMPLATES
from experiments.metrics import ExperimentMetrics


async def run_experiment() -> Dict[str, Any]:
    """
    Запуск полного эксперимента по сравнению всех доступных моделей
    
    Returns:
        Словарь с результатами эксперимента
    """
    logger.info("=" * 60)
    logger.info("🚀 ЗАПУСК ЭКСПЕРИМЕНТА: Сравнение LLM для задач ТЭА")
    logger.info("=" * 60)
    
    # Определяем, какие модели доступны для тестирования
    available_models = []
    
    if OPENAI_API_KEY:
        available_models.append("openai")
        logger.info("✅ OpenAI доступен")
    else:
        logger.warning("❌ OpenAI не доступен (нет API ключа)")
    
    if DEEPSEEK_API_KEY:
        available_models.append("deepseek")
        logger.info("✅ DeepSeek доступен")
    else:
        logger.warning("❌ DeepSeek не доступен (нет API ключа)")
    
    if GROK_API_KEY:
        available_models.append("grok")
        logger.info("✅ Grok доступен")
    else:
        logger.warning("❌ Grok не доступен (нет API ключа)")
    
    if not available_models:
        logger.error("❌ Нет доступных моделей для тестирования!")
        return {"error": "No models available"}
    
    logger.info(f"📋 Тестируемые модели: {', '.join(available_models)}")
    logger.info(f"📋 Количество тестов: {len(TEST_CASES)}")
    
    all_results = {}
    
    # Тестируем каждую модель
    for model_name in available_models:
        logger.info(f"\n{'='*50}")
        logger.info(f"🧪 ТЕСТИРОВАНИЕ МОДЕЛИ: {model_name}")
        logger.info(f"{'='*50}")
        
        try:
            # Создаем клиент для модели
            client = LLMClientFactory.create_client(model_name)
            model_info = client.get_model_info()
            
            logger.info(f"Модель: {model_info['provider']} {model_info['model']}")
            logger.info(f"Тип: {model_info['type']}")
            logger.info(f"Контекст: {model_info['context_window']} токенов")
            
            # Создаем сборщик метрик
            metrics = ExperimentMetrics(
                model_name=model_info['model'],
                model_provider=model_info['provider']
            )
            
            # Прогоняем все тесты
            for test_id, test_case in TEST_CASES.items():
                logger.info(f"\n  📝 Запуск теста: {test_case['name']}")
                logger.info(f"  Описание: {test_case['description']}")
                
                # Получаем шаблон промпта
                template_key = test_case['prompt_template']
                prompt_template = PROMPT_TEMPLATES.get(template_key, "")
                
                # Формируем промпт
                prompt = prompt_template.format(text=test_case['text'])
                
                # Создаем сообщения для API
                messages = [{"role": "user", "content": prompt}]
                
                # Отправляем запрос
                logger.info(f"  ⏳ Отправка запроса...")
                result = await client.ask(messages, temperature=0.3)  # Низкая температура для воспроизводимости
                
                # Записываем метрики
                metrics.record_call(
                    test_name=test_id,
                    prompt=prompt,
                    response=result["content"],
                    latency=result["latency"],
                    input_tokens=result.get("input_tokens"),
                    output_tokens=result.get("output_tokens"),
                    cost=result.get("cost"),
                    success="error" not in result,
                    error=result.get("error")
                )
                
                # Выводим краткий результат
                if "error" in result:
                    logger.info(f"  ❌ Ошибка: {result['error'][:100]}")
                else:
                    logger.info(f"  ✅ Завершено за {result['latency']:.2f} сек")
                    if result.get("input_tokens"):
                        logger.info(f"     Токены: in={result['input_tokens']}, out={result['output_tokens']}")
                    if result.get("cost"):
                        logger.info(f"     Стоимость: ${result['cost']:.6f}")
            
            # Сохраняем результаты для модели
            filename = metrics.save_to_file()
            stats = metrics.get_summary_stats()
            
            # Выводим статистику
            metrics.print_summary()
            
            all_results[model_name] = {
                "model_info": model_info,
                "stats": stats,
                "file": str(filename)
            }
            
        except Exception as e:
            logger.error(f"❌ Ошибка при тестировании {model_name}: {e}", exc_info=True)
            all_results[model_name] = {"error": str(e)}
    
    # Сохраняем сводный отчет
    summary = {
        "timestamp": datetime.now().isoformat(),
        "total_models": len(available_models),
        "models_tested": available_models,
        "total_tests": len(TEST_CASES),
        "test_cases": {k: v['name'] for k, v in TEST_CASES.items()},
        "results": all_results
    }
    
    summary_file = EXPERIMENT_RESULTS_DIR / f"experiment_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    logger.info("=" * 60)
    logger.info(f"✅ ЭКСПЕРИМЕНТ ЗАВЕРШЕН")
    logger.info(f"📊 Сводный отчет: {summary_file}")
    
    # Выводим сравнительную таблицу
    print_comparison_table(all_results)
    logger.info("=" * 60)
    
    return summary


def print_comparison_table(results: Dict[str, Any]) -> None:
    """
    Вывод сравнительной таблицы результатов
    
    Args:
        results: Словарь с результатами по моделям
    """
    print("\n" + "=" * 80)
    print("📊 СРАВНИТЕЛЬНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ")
    print("=" * 80)
    
    # Заголовок
    print(f"{'Модель':<20} {'Успешно':<10} {'Сред. задержка':<15} {'Всего токенов':<15} {'Стоимость':<12}")
    print("-" * 80)
    
    for model_name, data in results.items():
        if "error" in data:
            print(f"{model_name:<20} {'ОШИБКА':<10} {'-':<15} {'-':<15} {'-':<12}")
            continue
        
        stats = data.get("stats", {})
        
        success_rate = f"{stats.get('successful_calls', 0)}/{stats.get('total_calls', 0)}"
        avg_latency = f"{stats.get('avg_latency', 0):.2f}с"
        total_tokens = stats.get('total_input_tokens', 0) + stats.get('total_output_tokens', 0)
        total_cost = f"${stats.get('total_cost', 0):.4f}"
        
        print(f"{model_name:<20} {success_rate:<10} {avg_latency:<15} {total_tokens:<15} {total_cost:<12}")
    
    print("=" * 80)
    
    # Детальная информация по тестам
    print("\n📋 ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ ПО ТЕСТАМ:")
    print("-" * 80)
    
    # Получаем список всех тестов из первого успешного результата
    first_model = next((m for m in results.values() if "stats" in m), None)
    if first_model and "tests" in first_model["stats"]:
        test_names = list(first_model["stats"]["tests"].keys())
        
        for test_name in test_names:
            print(f"\n{test_name}:")
            for model_name, data in results.items():
                if "stats" in data and "tests" in data["stats"] and test_name in data["stats"]["tests"]:
                    test_stat = data["stats"]["tests"][test_name]
                    latency = test_stat.get('avg_latency', 0)
                    cost = test_stat.get('avg_cost', 0)
                    print(f"  {model_name:<10} - задержка: {latency:.2f}с, стоимость: ${cost:.6f}")