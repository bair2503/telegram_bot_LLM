"""
Общие обработчики команд бота:
- /start - приветствие
- /help - справка
- /model - информация о модели
- /stats - статистика
"""
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command

from app.services.llm_client import llm_client
from app.utils.keyboards import get_main_keyboard, get_analysis_keyboard
from app.config import logger
from app.models.user_session import user_sessions

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    """
    Обработчик команды /start
    Показывает приветственное сообщение и главное меню
    """
    user = message.from_user
    logger.info(f"Пользователь {user.id} (@{user.username}) запустил бота")
    
    welcome_text = (
        f"👋 <b>Привет, {user.first_name}!</b>\n\n"
        "Я <b>интеллектуальный агент для технико-экономического анализа</b> текста.\n\n"
        "📊 <b>Что я умею:</b>\n"
        "• Извлекать финансовые показатели из отчетов\n"
        "• Анализировать риски в документах\n"
        "• Сравнивать продукты и компании\n"
        "• Делать суммаризацию длинных текстов\n"
        "• Анализировать тональность новостей\n\n"
        "📁 <b>Поддерживаемые форматы:</b>\n"
        "PDF, Word (DOCX), Excel (XLSX), TXT, изображения (OCR)\n\n"
        "Выберите действие в меню ниже 👇"
    )
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_keyboard()
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    """
    Обработчик команды /help
    Показывает подробную справку по использованию
    """
    help_text = (
        "📚 <b>Справка по использованию</b>\n\n"
        
        "<b>📝 Работа с текстом:</b>\n"
        "1. Выберите тип анализа в меню\n"
        "2. Отправьте текст сообщением\n"
        "3. Получите результат\n\n"
        
        "<b>📁 Работа с файлами:</b>\n"
        "1. Выберите тип анализа\n"
        "2. Загрузите файл (PDF, DOCX, XLSX, TXT)\n"
        "3. Дождитесь обработки\n\n"
        
        "<b>🖼 Работа с изображениями:</b>\n"
        "• Я умею распознавать текст на фото (OCR)\n"
        "• Поддерживаются русский и английский языки\n\n"
        
        "<b>🔍 Типы анализа:</b>\n"
        "• <b>Извлечение сущностей</b> - поиск компаний, сумм, дат\n"
        "• <b>Суммаризация</b> - краткое содержание документа\n"
        "• <b>Анализ рисков</b> - выявление потенциальных проблем\n"
        "• <b>Сравнение</b> - анализ продуктов/компаний\n"
        "• <b>Тональность</b> - оценка эмоциональной окраски\n\n"
        
        "<b>⌨️ Команды:</b>\n"
        "/start - главное меню\n"
        "/help - эта справка\n"
        "/model - информация о текущей модели\n"
        "/stats - статистика использования\n"
        "/cancel - отменить текущее действие"
    )
    
    await message.answer(help_text)

@router.message(Command("model"))
async def cmd_model(message: Message):
    """
    Информация о текущей используемой модели
    """
    model_info = llm_client.get_model_info()
    
    info_text = (
        f"🤖 <b>Текущая модель: {model_info['provider']} {model_info['model']}</b>\n\n"
        f"📦 <b>Тип:</b> {model_info['type']}\n"
        f"🎯 <b>Контекстное окно:</b> {model_info['context_window']} токенов\n"
        f"💰 <b>Цены:</b> {model_info['pricing']}\n\n"
    )
    
    if model_info.get('capabilities'):
        info_text += f"⚙️ <b>Возможности:</b>\n"
        for cap in model_info['capabilities']:
            info_text += f"  • {cap}\n"
    
    await message.answer(info_text)

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """
    Статистика использования для текущего пользователя
    """
    from app.models.analysis_result import get_user_stats
    
    user_id = message.from_user.id
    stats = get_user_stats(user_id)
    
    if not stats or stats['total_requests'] == 0:
        await message.answer("📊 У вас пока нет статистики использования.")
        return
    
    stats_text = (
        f"📊 <b>Ваша статистика</b>\n\n"
        f"📝 Всего запросов: {stats['total_requests']}\n"
        f"📁 Файлов обработано: {stats['total_files']}\n"
        f"⏱ Среднее время ответа: {stats['avg_latency']:.2f} сек\n"
    )
    
    if stats.get('total_cost'):
        stats_text += f"💰 Всего потрачено: ${stats['total_cost']:.4f}\n"
    
    # Показываем распределение по типам анализа
    if stats.get('analysis_types'):
        stats_text += f"\n📋 <b>Типы анализов:</b>\n"
        for atype, count in stats['analysis_types'].items():
            type_names = {
                'extract': 'Извлечение сущностей',
                'summarize': 'Суммаризация',
                'risks': 'Анализ рисков',
                'compare': 'Сравнение',
                'sentiment': 'Тональность',
                'custom': 'Свой запрос'
            }
            name = type_names.get(atype, atype)
            stats_text += f"  • {name}: {count}\n"
    
    await message.answer(stats_text)

@router.message(Command("cancel"))
async def cmd_cancel(message: Message):
    """
    Отмена текущего действия
    """
    user_id = message.from_user.id
    
    # Очищаем сессию пользователя
    if user_id in user_sessions:
        user_sessions[user_id].clear()
    
    await message.answer(
        "✅ Действие отменено. Выберите новое действие в меню.",
        reply_markup=get_main_keyboard()
    )