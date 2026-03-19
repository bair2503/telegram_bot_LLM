"""
Модуль для обработки файлов различных форматов:
- PDF (.pdf)
- Word (.docx)
- Excel (.xlsx, .xls)
- Текстовые файлы (.txt, .csv)
- Изображения (.jpg, .png) - OCR
"""
import os
import tempfile
from typing import Dict, Any, Optional, List
import logging
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

# PDF
try:
    import PyPDF2
    import pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    logging.warning("PDF libraries not installed")

# Word
try:
    from docx import Document
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False
    logging.warning("python-docx not installed")

# Excel
try:
    import pandas as pd
    import openpyxl
    EXCEL_SUPPORT = True
except ImportError:
    EXCEL_SUPPORT = False
    logging.warning("pandas or openpyxl not installed")

# Images and OCR
try:
    from PIL import Image
    import pytesseract
    OCR_SUPPORT = True
except ImportError:
    OCR_SUPPORT = False
    logging.warning("PIL or pytesseract not installed")

# Text extraction
try:
    import chardet
    CHARDET_SUPPORT = True
except ImportError:
    CHARDET_SUPPORT = False
    logging.warning("chardet not installed")

logger = logging.getLogger(__name__)


class FileProcessor:
    """
    Класс для обработки загруженных файлов
    Поддерживает асинхронную обработку и извлечение текста из разных форматов
    """
    
    # Поддерживаемые расширения файлов
    SUPPORTED_EXTENSIONS = [
        '.pdf', '.docx', '.doc', 
        '.xlsx', '.xls', 
        '.txt', '.csv',
        '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff'
    ]
    
    def __init__(self, max_file_size_bytes: int = 50 * 1024 * 1024, temp_dir: Path = None):
        """
        Инициализация процессора файлов
        
        Args:
            max_file_size_bytes: Максимальный размер файла в байтах
            temp_dir: Директория для временных файлов
        """
        self.max_file_size_bytes = max_file_size_bytes
        self.temp_dir = temp_dir or Path(tempfile.gettempdir()) / "file_processor"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Пул потоков для CPU-bound операций
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        logger.info(f"✅ FileProcessor инициализирован. Временная директория: {self.temp_dir}")
    
    @property
    def supported_extensions(self) -> List[str]:
        """Список поддерживаемых расширений"""
        return self.SUPPORTED_EXTENSIONS
    
    async def process_file(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        Основной метод обработки файла
        Определяет тип файла и вызывает соответствующий обработчик
        
        Args:
            file_content: Содержимое файла в байтах
            filename: Имя файла
        
        Returns:
            Словарь с извлеченным текстом и метаданными
        """
        file_size = len(file_content)
        
        # Проверка размера
        if file_size > self.max_file_size_bytes:
            raise ValueError(
                f"Файл слишком большой. Максимальный размер: "
                f"{self.max_file_size_bytes / 1024 / 1024:.0f} МБ"
            )
        
        # Определяем расширение
        file_ext = Path(filename).suffix.lower()
        
        logger.info(f"Обработка файла: {filename}, расширение: {file_ext}, размер: {file_size} байт")
        
        # Выбираем обработчик по расширению
        if file_ext == '.pdf':
            return await self._process_pdf(file_content, filename)
        elif file_ext in ['.docx', '.doc']:
            return await self._process_docx(file_content, filename)
        elif file_ext in ['.xlsx', '.xls']:
            return await self._process_excel(file_content, filename)
        elif file_ext in ['.txt', '.csv']:
            return await self._process_text(file_content, filename)
        elif file_ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']:
            return await self._process_image(file_content, filename)
        else:
            raise ValueError(f"Неподдерживаемый формат файла: {file_ext}")
    
    async def _process_pdf(self, content: bytes, filename: str) -> Dict[str, Any]:
        """
        Обработка PDF файла
        """
        result = {
            'filename': filename,
            'file_type': 'pdf',
            'file_size': len(content),
            'text': '',
            'metadata': {},
            'tables': [],
            'pages': 0
        }
        
        if not PDF_SUPPORT:
            result['text'] = "PDF поддержка не установлена. Установите PyPDF2 и pdfplumber."
            return result
        
        # Сохраняем во временный файл для обработки
        temp_path = self.temp_dir / f"temp_{os.urandom(4).hex()}.pdf"
        temp_path.write_bytes(content)
        
        try:
            # Запускаем в пуле потоков, так как это CPU-bound операция
            loop = asyncio.get_event_loop()
            
            # Извлекаем текст с помощью PyPDF2
            def extract_pdf_text():
                text_parts = []
                tables_data = []
                
                with open(temp_path, 'rb') as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    
                    # Метаданные
                    if pdf_reader.metadata:
                        for key, value in pdf_reader.metadata.items():
                            clean_key = key.replace('/', '_')
                            result['metadata'][clean_key] = str(value)
                    
                    result['pages'] = len(pdf_reader.pages)
                    
                    # Извлекаем текст со всех страниц
                    for page_num, page in enumerate(pdf_reader.pages):
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(f"[Страница {page_num + 1}]\n{page_text}")
                
                # Пробуем извлечь таблицы с помощью pdfplumber
                try:
                    with pdfplumber.open(temp_path) as pdf:
                        for page_num, page in enumerate(pdf.pages):
                            tables = page.extract_tables()
                            for table_num, table in enumerate(tables):
                                if table and len(table) > 0:
                                    table_text = self._format_table(table)
                                    tables_data.append({
                                        'page': page_num + 1,
                                        'table_num': table_num + 1,
                                        'content': table_text,
                                        'data': table
                                    })
                except Exception as e:
                    logger.warning(f"Не удалось извлечь таблицы из PDF: {e}")
                
                return '\n\n'.join(text_parts), tables_data
            
            text, tables = await loop.run_in_executor(self.executor, extract_pdf_text)
            
            result['text'] = text
            result['tables'] = tables
            
        except Exception as e:
            logger.error(f"Ошибка при обработке PDF: {e}", exc_info=True)
            result['text'] = f"Ошибка при чтении PDF: {str(e)}"
        
        finally:
            # Удаляем временный файл
            if temp_path.exists():
                temp_path.unlink()
        
        return result
    
    async def _process_docx(self, content: bytes, filename: str) -> Dict[str, Any]:
        """
        Обработка Word документа
        """
        result = {
            'filename': filename,
            'file_type': 'docx',
            'file_size': len(content),
            'text': '',
            'metadata': {},
            'tables': []
        }
        
        if not DOCX_SUPPORT:
            result['text'] = "Word поддержка не установлена. Установите python-docx."
            return result
        
        try:
            from io import BytesIO
            
            loop = asyncio.get_event_loop()
            
            def extract_docx_text():
                doc = Document(BytesIO(content))
                
                # Метаданные
                core_properties = doc.core_properties
                metadata = {
                    'author': core_properties.author,
                    'created': str(core_properties.created),
                    'modified': str(core_properties.modified),
                    'title': core_properties.title,
                    'subject': core_properties.subject,
                    'paragraphs': len(doc.paragraphs),
                    'tables': len(doc.tables)
                }
                
                # Извлекаем текст из параграфов
                text_parts = []
                for para in doc.paragraphs:
                    if para.text.strip():
                        text_parts.append(para.text)
                
                # Извлекаем текст из таблиц
                tables_data = []
                for table_num, table in enumerate(doc.tables):
                    table_rows = []
                    for row in table.rows:
                        row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if row_text:
                            table_rows.append(' | '.join(row_text))
                    
                    if table_rows:
                        table_content = '\n'.join(table_rows)
                        text_parts.append(f"\n[Таблица {table_num + 1}]\n{table_content}")
                        tables_data.append({
                            'table_num': table_num + 1,
                            'content': table_content
                        })
                
                return '\n'.join(text_parts), metadata, tables_data
            
            text, metadata, tables = await loop.run_in_executor(self.executor, extract_docx_text)
            
            result['text'] = text
            result['metadata'] = metadata
            result['tables'] = tables
            
        except Exception as e:
            logger.error(f"Ошибка при обработке DOCX: {e}", exc_info=True)
            result['text'] = f"Ошибка при чтении DOCX: {str(e)}"
        
        return result
    
    async def _process_excel(self, content: bytes, filename: str) -> Dict[str, Any]:
        """
        Обработка Excel файла
        """
        result = {
            'filename': filename,
            'file_type': 'excel',
            'file_size': len(content),
            'text': '',
            'metadata': {},
            'tables': []
        }
        
        if not EXCEL_SUPPORT:
            result['text'] = "Excel поддержка не установлена. Установите pandas и openpyxl."
            return result
        
        try:
            from io import BytesIO
            
            loop = asyncio.get_event_loop()
            
            def extract_excel_data():
                excel_file = BytesIO(content)
                
                # Получаем информацию о листах
                xl = pd.ExcelFile(excel_file)
                sheet_names = xl.sheet_names
                
                metadata = {
                    'sheets': sheet_names,
                    'num_sheets': len(sheet_names)
                }
                
                text_parts = []
                tables_data = []
                
                # Обрабатываем каждый лист
                for sheet_name in sheet_names:
                    df = pd.read_excel(excel_file, sheet_name=sheet_name)
                    
                    text_parts.append(f"\n{'='*50}")
                    text_parts.append(f"ЛИСТ: {sheet_name}")
                    text_parts.append(f"{'='*50}")
                    
                    rows, cols = df.shape
                    text_parts.append(f"Размер: {rows} строк x {cols} столбцов")
                    
                    # Информация о колонках
                    text_parts.append(f"Колонки: {', '.join(df.columns.tolist())}")
                    
                    # Если данных мало, выводим всю таблицу
                    if rows <= 50 and cols <= 10:
                        table_str = df.to_string(index=False, max_colwidth=30)
                        text_parts.append(table_str)
                        
                        tables_data.append({
                            'sheet': sheet_name,
                            'data': df.to_dict('records'),
                            'text': table_str
                        })
                    else:
                        # Если таблица большая, выводим статистику и первые строки
                        text_parts.append(f"\nПервые 10 строк:")
                        text_parts.append(df.head(10).to_string(index=False, max_colwidth=30))
                        
                        # Основные статистики по числовым колонкам
                        numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns
                        if len(numeric_cols) > 0:
                            text_parts.append(f"\nСтатистика по числовым колонкам:")
                            stats = df[numeric_cols].describe().to_string()
                            text_parts.append(stats)
                        
                        tables_data.append({
                            'sheet': sheet_name,
                            'summary': {
                                'rows': rows,
                                'columns': cols,
                                'column_names': df.columns.tolist(),
                                'numeric_columns': numeric_cols.tolist()
                            },
                            'preview': df.head(10).to_dict('records')
                        })
                
                return '\n'.join(text_parts), metadata, tables_data
            
            text, metadata, tables = await loop.run_in_executor(self.executor, extract_excel_data)
            
            result['text'] = text
            result['metadata'] = metadata
            result['tables'] = tables
            
        except Exception as e:
            logger.error(f"Ошибка при обработке Excel: {e}", exc_info=True)
            result['text'] = f"Ошибка при чтении Excel: {str(e)}"
        
        return result
    
    async def _process_text(self, content: bytes, filename: str) -> Dict[str, Any]:
        """
        Обработка текстового файла
        """
        result = {
            'filename': filename,
            'file_type': 'text',
            'file_size': len(content),
            'text': '',
            'metadata': {},
            'tables': []
        }
        
        try:
            # Определяем кодировку
            encoding = 'utf-8'
            if CHARDET_SUPPORT:
                import chardet
                detection = chardet.detect(content)
                encoding = detection.get('encoding', 'utf-8')
            
            # Декодируем текст
            text = content.decode(encoding, errors='ignore')
            
            # Базовая статистика
            lines = text.split('\n')
            result['metadata'] = {
                'encoding': encoding,
                'lines': len(lines),
                'characters': len(text),
                'words': len(text.split())
            }
            
            # Проверяем, похоже ли на CSV
            if len(lines) > 1:
                first_line = lines[0]
                for delim in [',', ';', '\t', '|']:
                    if delim in first_line:
                        result['metadata']['possible_csv'] = True
                        result['metadata']['csv_delimiter'] = delim
                        break
            
            result['text'] = text
            
        except Exception as e:
            logger.error(f"Ошибка при обработке текстового файла: {e}")
            result['text'] = f"Ошибка при чтении текстового файла: {str(e)}"
        
        return result
    
    async def _process_image(self, content: bytes, filename: str) -> Dict[str, Any]:
        """
        Обработка изображения с OCR
        """
        result = {
            'filename': filename,
            'file_type': 'image',
            'file_size': len(content),
            'text': '',
            'metadata': {},
            'tables': []
        }
        
        if not OCR_SUPPORT:
            result['text'] = "OCR поддержка не установлена. Установите pillow и pytesseract."
            return result
        
        try:
            from io import BytesIO
            
            loop = asyncio.get_event_loop()
            
            def perform_ocr():
                # Открываем изображение
                image = Image.open(BytesIO(content))
                
                # Метаданные изображения
                metadata = {
                    'format': image.format,
                    'mode': image.mode,
                    'width': image.width,
                    'height': image.height
                }
                
                # Распознаем текст (русский и английский)
                text = pytesseract.image_to_string(image, lang='rus+eng')
                
                return text, metadata
            
            text, metadata = await loop.run_in_executor(self.executor, perform_ocr)
            
            result['text'] = f"[Текст, распознанный с изображения]\n{text}"
            result['metadata'] = metadata
            
        except Exception as e:
            logger.error(f"Ошибка при OCR: {e}", exc_info=True)
            result['text'] = f"Ошибка при OCR изображения: {str(e)}"
        
        return result
    
    def _format_table(self, table_data: List[List]) -> str:
        """
        Форматирование таблицы в читаемый текст
        """
        if not table_data:
            return ""
        
        # Находим максимальную ширину для каждого столбца
        col_widths = []
        for row in table_data:
            if not row:
                continue
            for i, cell in enumerate(row):
                if i >= len(col_widths):
                    col_widths.append(0)
                cell_str = str(cell) if cell is not None else ''
                col_widths[i] = max(col_widths[i], len(cell_str))
        
        # Форматируем таблицу
        lines = []
        for row in table_data:
            if not row:
                continue
            line = []
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    cell_str = str(cell) if cell is not None else ''
                    line.append(cell_str.ljust(col_widths[i]))
            if line:
                lines.append(' | '.join(line))
        
        return '\n'.join(lines)
    
    async def cleanup(self):
        """
        Очистка временных файлов
        """
        try:
            for file in self.temp_dir.glob("*"):
                if file.is_file():
                    file.unlink()
            logger.info("🧹 Временные файлы очищены")
        except Exception as e:
            logger.error(f"Ошибка при очистке временных файлов: {e}")