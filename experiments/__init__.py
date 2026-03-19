"""
Пакет для проведения экспериментов и сравнительного анализа LLM
"""
from experiments.test_cases import TEST_CASES, PROMPT_TEMPLATES
from experiments.metrics import ExperimentMetrics
from experiments.runner import run_experiment

__all__ = ['TEST_CASES', 'PROMPT_TEMPLATES', 'ExperimentMetrics', 'run_experiment']