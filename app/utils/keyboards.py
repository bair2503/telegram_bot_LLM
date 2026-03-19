"""
Клавиатуры для Telegram бота
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """
    Главная клавиатура с основными действиями
    """
    builder = ReplyKeyboardBuilder()
    
    builder.row(
        KeyboardButton(text="📊 Извлечь сущности"),
        KeyboardButton(text="📝 Суммаризация")
    )
    builder.row(
        KeyboardButton(text="⚠️ Анализ рисков"),
        KeyboardButton(text="🔍 Сравнить")
    )
    builder.row(
        KeyboardButton(text="😊 Тональность"),
        KeyboardButton(text="📋 Свой запрос")
    )
    builder.row(
        KeyboardButton(text="❓ Помощь"),
        KeyboardButton(text="📊 Статистика")
    )
    
    return builder.as_markup(resize_keyboard=True)


def get_analysis_keyboard(show_back: bool = False) -> InlineKeyboardMarkup:
    """
    Инлайн клавиатура с типами анализа
    
    Args:
        show_back: Показывать кнопку "Назад"
    """
    builder = InlineKeyboardBuilder()
    
    # Основные кнопки
    builder.row(
        InlineKeyboardButton(text="📊 Извлечь сущности", callback_data="analysis_extract"),
        InlineKeyboardButton(text="📝 Суммаризация", callback_data="analysis_summarize"),
        width=2
    )
    builder.row(
        InlineKeyboardButton(text="⚠️ Анализ рисков", callback_data="analysis_risks"),
        InlineKeyboardButton(text="🔍 Сравнение", callback_data="analysis_compare"),
        width=2
    )
    builder.row(
        InlineKeyboardButton(text="😊 Тональность", callback_data="analysis_sentiment"),
        InlineKeyboardButton(text="📋 Свой запрос", callback_data="analysis_custom"),
        width=2
    )
    
    # Дополнительные кнопки
    extra_buttons = []
    
    if show_back:
        extra_buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_menu"))
    
    extra_buttons.append(InlineKeyboardButton(text="❓ Помощь", callback_data="help_analysis"))
    
    if extra_buttons:
        builder.row(*extra_buttons, width=len(extra_buttons))
    
    return builder.as_markup()


def get_confirmation_keyboard() -> InlineKeyboardMarkup:
    """
    Клавиатура для подтверждения действий
    """
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_process_file"),
        InlineKeyboardButton(text="❌ Отмена", callback_data="confirm_cancel"),
        width=2
    )
    return builder.as_markup()


def get_file_options_keyboard() -> InlineKeyboardMarkup:
    """
    Клавиатура с опциями обработки файла
    """
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Извлечь данные", callback_data="file_extract"),
        InlineKeyboardButton(text="📝 Суммаризировать", callback_data="file_summarize"),
        width=2
    )
    builder.row(
        InlineKeyboardButton(text="⚠️ Найти риски", callback_data="file_risks"),
        InlineKeyboardButton(text="📈 Анализ таблиц", callback_data="file_tables"),
        width=2
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="file_cancel"),
        width=1
    )
    return builder.as_markup()


def get_pagination_keyboard(current: int, total: int, prefix: str) -> InlineKeyboardMarkup:
    """
    Клавиатура для пагинации
    
    Args:
        current: Текущая страница
        total: Всего страниц
        prefix: Префикс для callback_data
    """
    builder = InlineKeyboardBuilder()
    
    buttons = []
    
    if current > 1:
        buttons.append(InlineKeyboardButton(
            text="◀️",
            callback_data=f"{prefix}_page_{current - 1}"
        ))
    
    buttons.append(InlineKeyboardButton(
        text=f"{current}/{total}",
        callback_data="current_page"
    ))
    
    if current < total:
        buttons.append(InlineKeyboardButton(
            text="▶️",
            callback_data=f"{prefix}_page_{current + 1}"
        ))
    
    builder.row(*buttons, width=3)
    
    return builder.as_markup()