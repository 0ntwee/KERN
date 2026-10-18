"""
Симулятор реальных сенсоров с шумом, дрейфом и аномалиями.
Показывает, как система работает в неидеальных условиях.
"""
import random
import math
from typing import List, Optional


class NoisySensor:
    """
    Симулятор сенсора с реалистичными помехами.
    
    Параметры:
        - base_value: базовое значение (идеальное показание)
        - noise_level: уровень гауссова шума (стандартное отклонение)
        - drift_rate: скорость дрейфа калибровки (изменение за тик)
        - outlier_probability: вероятность внезапного выброса (0.0 - 1.0)
        - outlier_magnitude: множитель для выброса (например, 5.0 = 5x от нормы)
    """
    
    def __init__(
        self,
        base_value: float,
        noise_level: float = 0.0,
        drift_rate: float = 0.0,
        outlier_probability: float = 0.0,
        outlier_magnitude: float = 5.0,
        seed: Optional[int] = None
    ):
        self.base_value = base_value
        self.noise_level = noise_level
        self.drift_rate = drift_rate
        self.outlier_probability = outlier_probability
        self.outlier_magnitude = outlier_magnitude
        
        self.current_drift = 0.0
        self.reading_history: List[float] = []
        
        if seed is not None:
            random.seed(seed)
    
    def read(self) -> float:
        """
        Генерирует показание сенсора с шумом, дрейфом и возможными выбросами.
        
        Returns:
            Значение сенсора (float)
        """
        # 1. Базовое значение + накопленный дрейф
        value = self.base_value + self.current_drift
        
        # 2. Добавляем гауссов шум
        if self.noise_level > 0:
            noise = random.gauss(0, self.noise_level)
            value += noise
        
        # 3. Проверяем на выброс
        if self.outlier_probability > 0 and random.random() < self.outlier_probability:
            # Выброс: случайное отклонение в любую сторону
            direction = random.choice([-1, 1])
            outlier = direction * self.outlier_magnitude * self.noise_level
            value += outlier
        
        # 4. Увеличиваем дрейф
        self.current_drift += self.drift_rate
        
        # 5. Сохраняем в историю
        self.reading_history.append(value)
        
        return round(value, 2)
    
    def get_filtered_value(self, window_size: int = 5) -> Optional[float]:
        """
        Возвращает отфильтрованное значение (скользящее среднее).
        
        Args:
            window_size: размер окна для усреднения
        
        Returns:
            Отфильтрованное значение или None, если недостаточно данных
        """
        if len(self.reading_history) < window_size:
            return None
        
        recent_readings = self.reading_history[-window_size:]
        return round(sum(recent_readings) / len(recent_readings), 2)
    
    def get_median_filtered(self, window_size: int = 5) -> Optional[float]:
        """
        Возвращает медианное значение (лучше подавляет выбросы).
        
        Args:
            window_size: размер окна
        
        Returns:
            Медианное значение или None
        """
        if len(self.reading_history) < window_size:
            return None
        
        recent_readings = sorted(self.reading_history[-window_size:])
        mid = len(recent_readings) // 2
        
        if len(recent_readings) % 2 == 0:
            median = (recent_readings[mid - 1] + recent_readings[mid]) / 2
        else:
            median = recent_readings[mid]
        
        return round(median, 2)
    
    def detect_anomaly(self, threshold: float = 3.0) -> bool:
        """
        Проверяет, является ли последнее показание аномальным.
        Сравнивает текущее значение со статистикой предыдущих значений.
        
        Args:
            threshold: порог в стандартных отклонениях (обычно 2.0-3.0)
        
        Returns:
            True, если обнаружена аномалия
        """
        if len(self.reading_history) < 10:
            return False
        
        recent = self.reading_history[-10:]
        
        # Базовая линия: первые 9 показаний (без текущего, которое мы проверяем)
        baseline = recent[:-1]
        current_reading = recent[-1]
        
        mean = sum(baseline) / len(baseline)
        variance = sum((x - mean) ** 2 for x in baseline) / len(baseline)
        std_dev = math.sqrt(variance)
        
        if std_dev == 0:
            # Если все предыдущие показания были идеально одинаковыми, 
            # любое заметное отклонение считаем аномалией
            return abs(current_reading - mean) > (threshold * 0.5)
        
        # Считаем отклонение текущего показания от базовой линии
        deviation = abs(current_reading - mean) / std_dev
        
        return deviation > threshold
    
    def reset(self):
        """Сброс сенсора к начальным условиям."""
        self.current_drift = 0.0
        self.reading_history = []
    
    def get_stats(self) -> dict:
        """Возвращает статистику показаний."""
        if not self.reading_history:
            return {"count": 0}
        
        readings = self.reading_history
        return {
            "count": len(readings),
            "min": min(readings),
            "max": max(readings),
            "mean": round(sum(readings) / len(readings), 2),
            "last": readings[-1],
            "drift": round(self.current_drift, 2)
        }
