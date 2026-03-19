"""
Обработчики файлов и документов
"""
from aiogram import Router, F
from aiogram.types import Message, Document, PhotoSize
from aiogram.filters import StateFilter
from pathlib import Path

from app.models.user_session import user_sessions
from app.services.file_processor import FileProcessor
from app.services.llm_client import llm_client
from app.services.prompts import get_prompt_for_analysis, get_file_analysis_prompt
from app.utils.keyboards import get_analysis_keyboard, get_confirmation_keyboard
from app.models.analysis_result import save_analysis_result
from app.config import logger, MAX_FILE_SIZE_BYTES, TEMP_DIR
import time
import os

router = Router()

# Инициализация процессора файлов
file_processor = FileProcessor(max_file_size_bytes=MAX_FILE_SIZE_BYTES, temp_dir=TEMP_DIR)

# Поддерживаемые MIME типы
SUPPORTED_MIME_TYPES = {
    'application/pdf': 'pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
    'application/msword': 'doc',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx',
    'application/vnd.ms-excel': 'xls',
    'text/plain': 'txt',
    'text/csv': 'csv',
    'image/jpeg': 'jpg',
    'image/png': 'png'
}

@router.message(F.document, StateFilter(None))
async def handle_document(message: Message):
    """
    Обработка загруженных документов
    """
    user_id = message.from_user.id
    document: Document = message.document
    
    # Проверяем, есть ли активная сессия
    if user_id not in user_sessions or not user_sessions[user_id].get("waiting_for_input"):
        await message.answer(
            "Сначала выберите тип анализа в меню:",
            reply_markup=get_analysis_keyboard()
        )
        return
    
    session = user_sessions[user_id]
    analysis_type = session.get("analysis_type", "custom")
    
    # Проверяем расширение файла
    file_ext = Path(document.file_name).suffix.lower()
    if file_ext not in file_processor.supported_extensions:
        await message.answer(
            f"❌ Неподдерживаемый формат файла: {file_ext}\n"
            f"Поддерживаемые форматы: {', '.join(file_processor.supported_extensions)}"
        )
        return
    
    # Отправляем сообщение о начале загрузки
    status_msg = await message.answer(
        f"📥 Загружаю файл: {document.file_name}...\n"
        f"Размер: {document.file_size / 1024 / 1024:.1f} МБ"
    )
    
    try:
        # Скачиваем файл
        file_info = await message.bot.get_file(document.file_id)
        file_content = await message.bot.download_file(file_info.file_path)
        file_bytes = file_content.read()
        
        # Проверяем размер
        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            await status_msg.edit_text(
                f"❌ Файл слишком большой. Максимальный размер: {MAX_FILE_SIZE_BYTES / 1024 / 1024:.0f} МБ"
            )
            return
        
        await status_msg.edit_text(
            f"🔄 Обрабатываю файл {document.file_name}...\n"
            f"Это может занять некоторое время в зависимости от размера."
        )
        
        start_time = time.time()
        
        # Обрабатываем файл
        file_result = await file_processor.process_file(file_bytes, document.file_name)
        
        processing_time = time.time() - start_time
        logger.info(f"Файл обработан за {processing_time:.2f} сек, символов: {len(file_result['text'])}")
        
        # Сохраняем информацию о файле в сессии
        session["current_file"] = {
            "filename": document.file_name,
            "file_type": file_result['file_type'],
            "text_length": len(file_result['text'])
        }
        
        # Формируем промпт для анализа
        if analysis_type == "custom":
            prompt = get_file_analysis_prompt(file_result)
        else:
            context = file_result['text']
            if len(context) > 10000:  # Ограничиваем длину для API
                context = context[:10000] + "...\n[текст обрезан из-за длины]"
            prompt = get_prompt_for_analysis(analysis_type, context, is_file=True)
        
        await status_msg.edit_text("🤖 Анализирую содержимое с помощью ИИ...")
        
        # Отправляем запрос к LLM
        messages = [{"role": "user", "content": prompt}]
        result = await llm_client.ask(messages)
        
        total_time = time.time() - start_time
        
        # Сохраняем результат
        save_analysis_result(
            user_id=user_id,
            analysis_type=analysis_type,
            input_text=f"[Файл: {document.file_name}]",
            result_text=result["content"],
            latency=total_time,
            tokens_in=result.get("input_tokens"),
            tokens_out=result.get("output_tokens"),
            cost=result.get("cost"),
            file_info={
                "filename": document.file_name,
                "file_type": file_result['file_type'],
                "file_size": len(file_bytes)
            }
        )
        
        # Формируем ответ
        response_text = (
            f"📊 <b>Анализ файла: {document.file_name}</b>\n\n"
            f"{result['content']}\n\n"
            f"---\n"
            f"📄 Тип: {file_result['file_type']}\n"
            f"📏 Размер: {len(file_bytes) / 1024 / 1024:.1f} МБ\n"
        )
        
        if file_result.get('tables'):
            response_text += f"📊 Таблиц найдено: {len(file_result['tables'])}\n"
        
        if result.get("cost"):
            response_text += f"⏱ Время: {total_time:.2f} сек | 💰 Стоимость: ${result['cost']:.6f}\n"
        
        if file_result.get('metadata'):
            response_text += f"\n📋 <b>Метаданные файла:</b>\n"
            for key, value in list(file_result['metadata'].items())[:5]:  # Топ-5 метаданных
                response_text += f"  • {key}: {value}\n"
        
        # Удаляем статусное сообщение
        await status_msg.delete()
        
        # Отправляем результат
        await message.answer(response_text)
        
        # Предлагаем следующие действия
        await message.answer(
            "Что хотите сделать дальше?",
            reply_markup=get_analysis_keyboard()
        )
        
        # Очищаем флаг ожидания
        session["waiting_for_input"] = False
        
    except Exception as e:
        logger.error(f"Ошибка при обработке файла: {e}", exc_info=True)
        await status_msg.edit_text(
            f"❌ Ошибка при обработке файла: {str(e)}\n"
            "Попробуйте другой файл или формат."
        )

@router.message(F.photo, StateFilter(None))
async def handle_photo(message: Message):
    """
    Обработка фотографий (OCR)
    """
    user_id = message.from_user.id
    photo: PhotoSize = message.photo[-1]  # Берем фото максимального размера
    
    # Проверяем, есть ли активная сессия
    if user_id not in user_sessions or not user_sessions[user_id].get("waiting_for_input"):
        await message.answer(
            "Сначала выберите тип анализа в меню:",
            reply_markup=get_analysis_keyboard()
        )
        return
    
    session = user_sessions[user_id]
    analysis_type = session.get("analysis_type", "custom")
    
    status_msg = await message.answer("📥 Загружаю изображение...")
    
    try:
        # Скачиваем фото
        file_info = await message.bot.get_file(photo.file_id)
        file_content = await message.bot.download_file(file_info.file_path)
        file_bytes = file_content.read()
        
        await status_msg.edit_text("🔄 Распознаю текст на изображении (OCR)...")
        
        start_time = time.time()
        
        # Обрабатываем изображение
        file_result = await file_processor.process_file(
            file_bytes, 
            f"image_{photo.file_id}.jpg"
        )
        
        if not file_result['text'] or len(file_result['text']) < 10:
            await status_msg.edit_text(
                "❌ Не удалось распознать текст на изображении.\n"
                "Попробуйте:\n"
                "• Использовать более четкое изображение\n"
                "• Обрезать лишнее\n"
                "• Увеличить контрастность"
            )
            return
        
        processing_time = time.time() - start_time
        logger.info(f"OCR выполнено за {processing_time:.2f} сек, распознано символов: {len(file_result['text'])}")
        
        # Формируем промпт
        if analysis_type == "custom":
            prompt = f"Проанализируй текст, распознанный с изображения:\n\n{file_result['text']}"
        else:
            prompt = get_prompt_for_analysis(analysis_type, file_result['text'])
        
        await status_msg.edit_text("🤖 Анализирую распознанный текст...")
        
        messages = [{"role": "user", "content": prompt}]
        result = await llm_client.ask(messages)
        
        total_time = time.time() - start_time
        
        # Сохраняем результат
        save_analysis_result(
            user_id=user_id,
            analysis_type=analysis_type,
            input_text="[OCR изображения]",
            result_text=result["content"],
            latency=total_time,
            tokens_in=result.get("input_tokens"),
            tokens_out=result.get("output_tokens"),
            cost=result.get("cost"),
            file_info={
                "filename": "image.jpg",
                "file_type": "image",
                "file_size": len(file_bytes)
            }
        )
        
        # Формируем ответ
        response_text = (
            f"📸 <b>Анализ изображения</b>\n\n"
            f"{result['content']}\n\n"
            f"---\n"
            f"📝 Распознано символов: {len(file_result['text'])}\n"
        )
        
        if result.get("cost"):
            response_text += f"⏱ Время: {total_time:.2f} сек | 💰 Стоимость: ${result['cost']:.6f}\n"
        
        # Показываем первые 200 символов распознанного текста
        preview = file_result['text'][:200] + "..." if len(file_result['text']) > 200 else file_result['text']
        response_text += f"\n📋 <b>Предпросмотр распознанного текста:</b>\n<code>{preview}</code>"
        
        await status_msg.delete()
        await message.answer(response_text)
        
        # Предлагаем следующие действия
        await message.answer(
            "Что хотите сделать дальше?",
            reply_markup=get_analysis_keyboard()
        )
        
        session["waiting_for_input"] = False
        
    except Exception as e:
        logger.error(f"Ошибка при обработке изображения: {e}", exc_info=True)
        await status_msg.edit_text(
            f"❌ Ошибка при обработке изображения: {str(e)}\n"
            "Попробуйте другое изображение."
        )