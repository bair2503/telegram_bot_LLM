"""
Обработчики inline callback кнопок
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery

from app.models.user_session import user_sessions
from app.utils.keyboards import get_analysis_keyboard
from app.config import logger

router = Router()

# Словарь с названиями типов анализа
ANALYSIS_NAMES = {
    "extract": "📊 Извлечение сущностей",
    "summarize": "📝 Суммаризация",
    "risks": "⚠️ Анализ рисков",
    "compare": "🔍 Сравнение продуктов",
    "sentiment": "😊 Анализ тональности",
    "custom": "📋 Свой запрос"
}

# Словарь с описаниями типов анализа
ANALYSIS_DESCRIPTIONS = {
    "extract": (
        "🔍 <b>Извлечение сущностей</b>\n\n"
        "Я найду в тексте:\n"
        "• Названия компаний и организаций\n"
        "• Финансовые показатели (выручка, прибыль)\n"
        "• Даты и сроки\n"
        "• Суммы контрактов\n"
        "• Ключевых лиц\n\n"
        "Отправьте текст или файл для анализа."
    ),
    "summarize": (
        "📝 <b>Суммаризация</b>\n\n"
        "Я сделаю краткое содержание документа:\n"
        "• Выделю главную мысль\n"
        "• Перечислю ключевые факты\n"
        "• Сформулирую выводы\n\n"
        "Отправьте текст или файл для суммаризации."
    ),
    "risks": (
        "⚠️ <b>Анализ рисков</b>\n\n"
        "Я выявлю потенциальные риски:\n"
        "• Финансовые риски\n"
        "• Операционные риски\n"
        "• Рыночные риски\n"
        "• Правовые риски\n\n"
        "Для каждого риска укажу уровень и способы минимизации."
    ),
    "compare": (
        "🔍 <b>Сравнение продуктов</b>\n\n"
        "Я сравню объекты по параметрам:\n"
        "• Цена и стоимость\n"
        "• Функциональность\n"
        "• Преимущества и недостатки\n"
        "• Целевая аудитория\n\n"
        "Опишите, что нужно сравнить."
    ),
    "sentiment": (
        "😊 <b>Анализ тональности</b>\n\n"
        "Я оценю эмоциональную окраску:\n"
        "• Общая тональность текста\n"
        "• Отношение к компаниям/продуктам\n"
        "• Позитивные и негативные факторы\n"
        "• Рекомендации по реагированию"
    ),
    "custom": (
        "📋 <b>Свой запрос</b>\n\n"
        "Напишите любой запрос, и я постараюсь помочь.\n"
        "Например:\n"
        "• 'Сделай SWOT-анализ этого описания'\n"
        "• 'Найди все технические характеристики'\n"
        "• 'Оцени инвестиционную привлекательность'"
    )
}

@router.callback_query(F.data.startswith("analysis_"))
async def process_analysis_choice(callback: CallbackQuery):
    """
    Обработка выбора типа анализа из меню
    """
    analysis_type = callback.data.replace("analysis_", "")
    user_id = callback.from_user.id
    
    logger.info(f"Пользователь {user_id} выбрал анализ: {analysis_type}")
    
    # Сохраняем выбор пользователя
    user_sessions[user_id] = {
        "analysis_type": analysis_type,
        "waiting_for_input": True,  # Ждем текст или файл
        "input_type": None  # Будет определено при получении
    }
    
    # Отправляем описание выбранного анализа
    description = ANALYSIS_DESCRIPTIONS.get(
        analysis_type, 
        "Выберите тип анализа и отправьте данные."
    )
    
    await callback.message.edit_text(
        description,
        reply_markup=get_analysis_keyboard(show_back=True)
    )
    
    await callback.answer()

@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery):
    """
    Возврат в главное меню
    """
    user_id = callback.from_user.id
    
    # Очищаем сессию
    if user_id in user_sessions:
        user_sessions[user_id].clear()
    
    await callback.message.edit_text(
        "Выберите тип анализа:",
        reply_markup=get_analysis_keyboard()
    )
    
    await callback.answer()

@router.callback_query(F.data.startswith("confirm_"))
async def process_confirmation(callback: CallbackQuery):
    """
    Обработка подтверждений (для сложных операций)
    """
    action = callback.data.replace("confirm_", "")
    
    if action == "process_file":
        user_id = callback.from_user.id
        
        # Получаем информацию о файле из сессии
        session = user_sessions.get(user_id, {})
        file_info = session.get("pending_file", {})
        
        if file_info:
            # Подтверждаем обработку
            await callback.message.edit_text(
                f"✅ Начинаю обработку файла {file_info.get('filename', '')}...\n"
                "Это может занять несколько минут."
            )
            # Здесь будет запуск обработки
        else:
            await callback.message.edit_text(
                "❌ Информация о файле потеряна. Попробуйте загрузить снова."
            )
    
    elif action == "cancel":
        await callback.message.edit_text(
            "❌ Действие отменено.",
            reply_markup=get_analysis_keyboard()
        )
    
    await callback.answer()

@router.callback_query(F.data == "help_analysis")
async def help_analysis(callback: CallbackQuery):
    """
    Помощь по текущему типу анализа
    """
    user_id = callback.from_user.id
    session = user_sessions.get(user_id, {})
    analysis_type = session.get("analysis_type", "custom")
    
    help_text = ANALYSIS_DESCRIPTIONS.get(analysis_type, ANALYSIS_DESCRIPTIONS["custom"])
    
    await callback.message.answer(help_text)
    await callback.answer()