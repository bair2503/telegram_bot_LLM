"""
Обработчики текстовых сообщений
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import StateFilter

from app.models.user_session import user_sessions
from app.services.llm_client import llm_client
from app.services.prompts import get_prompt_for_analysis
from app.utils.keyboards import get_analysis_keyboard, get_main_keyboard
from app.models.analysis_result import save_analysis_result
from app.config import logger
import time

router = Router()

@router.message(F.text, StateFilter(None))
async def handle_text(message: Message):
    """
    Обработка текстовых сообщений
    """
    user_id = message.from_user.id
    user_text = message.text
    
    # Проверяем, есть ли активная сессия с выбранным типом анализа
    if user_id in user_sessions and user_sessions[user_id].get("waiting_for_input"):
        session = user_sessions[user_id]
        analysis_type = session.get("analysis_type", "custom")
        
        # Помечаем, что получили текст
        session["input_type"] = "text"
        
        # Отправляем сообщение о начале обработки
        processing_msg = await message.answer(
            "🔄 Анализирую текст... Это займет несколько секунд."
        )
        
        start_time = time.time()
        
        try:
            # Получаем промпт для выбранного типа анализа
            prompt = get_prompt_for_analysis(analysis_type, user_text)
            
            # Отправляем запрос к LLM
            messages = [{"role": "user", "content": prompt}]
            result = await llm_client.ask(messages)
            
            latency = time.time() - start_time
            
            # Сохраняем результат
            save_analysis_result(
                user_id=user_id,
                analysis_type=analysis_type,
                input_text=user_text,
                result_text=result["content"],
                latency=latency,
                tokens_in=result.get("input_tokens"),
                tokens_out=result.get("output_tokens"),
                cost=result.get("cost")
            )
            
            # Формируем ответ
            response_text = result["content"]
            
            # Добавляем мета-информацию, если нужно
            if result.get("cost") is not None:
                response_text += f"\n\n---\n⏱ {latency:.2f} сек | 💰 ${result['cost']:.6f}"
            
            # Удаляем сообщение о обработке
            await processing_msg.delete()
            
            # Отправляем результат
            await message.answer(
                response_text,
                reply_markup=get_main_keyboard()
            )
            
            # Очищаем сессию или предлагаем продолжить
            if result.get("cost", 0) > 0.01:  # Если запрос был дорогим, предлагаем продолжить
                await message.answer(
                    "Что хотите сделать дальше?",
                    reply_markup=get_analysis_keyboard()
                )
            else:
                # Очищаем сессию
                user_sessions[user_id]["waiting_for_input"] = False
            
        except Exception as e:
            logger.error(f"Ошибка при анализе текста: {e}", exc_info=True)
            await processing_msg.edit_text(
                f"❌ Произошла ошибка при анализе: {str(e)}\n"
                "Попробуйте еще раз или выберите другой тип анализа."
            )
    
    else:
        # Если нет активной сессии, предлагаем выбрать тип анализа
        await message.answer(
            "Сначала выберите тип анализа в меню:",
            reply_markup=get_analysis_keyboard()
        )

@router.message(F.text, F.text.startswith("📊"))
async def handle_emoji_commands(message: Message):
    """
    Обработка команд, начинающихся с эмодзи (для удобства)
    """
    text = message.text
    
    # Сопоставление текста с типами анализа
    command_map = {
        "📊 Извлечь сущности": "extract",
        "📝 Суммаризация": "summarize",
        "⚠️ Анализ рисков": "risks",
        "🔍 Сравнить": "compare",
        "😊 Тональность": "sentiment",
        "📋 Свой запрос": "custom"
    }
    
    for cmd_text, analysis_type in command_map.items():
        if text.startswith(cmd_text):
            # Устанавливаем тип анализа
            user_sessions[message.from_user.id] = {
                "analysis_type": analysis_type,
                "waiting_for_input": True
            }
            
            await message.answer(
                f"✅ Выбран анализ: {cmd_text}\n"
                f"Теперь отправьте текст или файл для обработки."
            )
            return
    
    # Если не нашли соответствие, передаем в обычный обработчик
    await handle_text(message)