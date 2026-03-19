"""Простые тесты для проверки работы CI/CD."""

def test_imports():
    """Проверка импорта модулей."""
    try:
        import app
        import app.config
        import app.bot
        assert True
    except ImportError as e:
        assert False, f"Ошибка импорта: {e}"

def test_config():
    """Проверка конфигурации."""
    from app.config import MAX_FILE_SIZE_MB
    assert MAX_FILE_SIZE_MB == 50
