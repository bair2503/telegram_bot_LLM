# Используем официальный образ Python
FROM python:3.11-slim

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-rus \
    tesseract-ocr-eng \
    libmagic1 \
    poppler-utils \
    libjpeg-dev \
    libpng-dev \
    ca-certificates \
    wget \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем файл с зависимостями
COPY requirements.txt .

# Обновляем pip и устанавливаем конфигурацию (ИСПРАВЛЕНО)
RUN pip install --upgrade pip && \
    pip config set global.timeout "120" && \
    pip config set global.index-url "https://pypi.org/simple" && \
    pip config set global.trusted-host "pypi.org" && \
    pip config set global.trusted-host "files.pythonhosted.org" && \
    pip config set global.trusted-host "pypi.python.org"

# Устанавливаем зависимости частями для лучшей отладки
RUN pip install --no-cache-dir --default-timeout=120 \
    aiogram==3.4.1 \
    python-dotenv==1.0.0 \
    fastapi==0.104.1 \
    uvicorn[standard]==0.24.0

RUN pip install --no-cache-dir --default-timeout=120 \
    httpx==0.25.1 \
    requests==2.31.0

RUN pip install --no-cache-dir --default-timeout=120 \
    openai>=1.3.0

RUN pip install --no-cache-dir --default-timeout=120 \
    PyPDF2==3.0.1 \
    pdfplumber==0.10.3

RUN pip install --no-cache-dir --default-timeout=120 \
    python-docx==0.8.11

RUN pip install --no-cache-dir --default-timeout=120 \
    pandas==2.1.3 \
    openpyxl==3.1.2 \
    xlrd==2.0.1

RUN pip install --no-cache-dir --default-timeout=120 \
    pillow==10.1.0 \
    pytesseract==0.3.10

RUN pip install --no-cache-dir --default-timeout=120 \
    python-magic==0.4.27 \
    chardet==5.2.0 \
    python-multipart==0.0.6 \
    aiofiles==23.2.1

RUN pip install --no-cache-dir --default-timeout=120 \
    loguru==0.7.2

RUN pip install --no-cache-dir --default-timeout=120 \
    pytest==7.4.3 \
    pytest-asyncio==0.21.1

# Копируем код приложения
COPY ./app ./app
COPY ./experiments ./experiments

# Копируем .env файл
COPY .env .env

# Создаем директории для данных и логов
RUN mkdir -p /app/data/temp /app/data/experiment_results /app/logs && \
    chmod 777 /app/data /app/logs

# Открываем порт
EXPOSE 8000

# Команда для запуска приложения
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]