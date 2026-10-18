"""Тесты для симулятора сенсоров."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from services.sensors import NoisySensor


def test_basic_reading():
    print("🧪 Тест 1: Базовое показание без шума")
    sensor = NoisySensor(base_value=25.0, seed=42)
    
    reading = sensor.read()
    assert reading == 25.0, f"Ожидалось 25.0, получено {reading}"
    print(f"   ✅ Показание: {reading}°C (без шума)")


def test_noisy_reading():
    print("\n🧪 Тест 2: Показание с гауссовым шумом")
    sensor = NoisySensor(base_value=25.0, noise_level=1.0, seed=42)
    
    readings = [sensor.read() for _ in range(10)]
    print(f"   Показания: {readings}")
    
    # Все показания должны быть около 25.0 (±3σ)
    assert all(22.0 <= r <= 28.0 for r in readings), "Показания вышли за пределы 3σ"
    print("   ✅ Все показания в пределах нормы")


def test_drift():
    print("\n🧪 Тест 3: Дрейф калибровки")
    sensor = NoisySensor(base_value=25.0, drift_rate=0.5, seed=42)
    
    readings = [sensor.read() for _ in range(10)]
    print(f"   Первые 10 показаний: {readings[:5]}...")
    
    # Дрейф должен накапливаться
    assert readings[-1] > readings[0], "Дрейф не накапливается"
    stats = sensor.get_stats()
    assert stats["drift"] == 5.0, f"Ожидался дрейф 5.0, получено {stats['drift']}"
    print(f"   ✅ Дрейф накоплен: {stats['drift']}°C")


def test_outliers():
    print("\n Тест 4: Выбросы (аномалии)")
    sensor = NoisySensor(
        base_value=25.0,
        noise_level=1.0,
        outlier_probability=0.3,  # 30% шанс выброса
        outlier_magnitude=10.0,
        seed=42
    )
    
    readings = [sensor.read() for _ in range(100)]
    outliers = [r for r in readings if abs(r - 25.0) > 5.0]
    
    print(f"   Всего показаний: {len(readings)}")
    print(f"   Выбросов обнаружено: {len(outliers)}")
    
    assert len(outliers) > 0, "Выбросы не сгенерированы"
    print("   ✅ Выбросы присутствуют в данных")


def test_filtering():
    print("\n🧪 Тест 5: Фильтрация (скользящее среднее)")
    sensor = NoisySensor(base_value=25.0, noise_level=2.0, seed=42)
    
    # Генерируем шумные данные
    for _ in range(20):
        sensor.read()
    
    raw_last = sensor.reading_history[-1]
    filtered = sensor.get_filtered_value(window_size=5)
    median_filtered = sensor.get_median_filtered(window_size=5)
    
    print(f"   Сырое последнее: {raw_last}")
    print(f"   Скользящее среднее: {filtered}")
    print(f"   Медианный фильтр: {median_filtered}")
    
    assert filtered is not None, "Фильтр не работает"
    assert median_filtered is not None, "Медианный фильтр не работает"
    
    # Отфильтрованные значения должны быть ближе к 25.0
    assert abs(filtered - 25.0) < abs(raw_last - 25.0) or abs(raw_last - 25.0) < 1.0
    print("   ✅ Фильтрация работает корректно")


def test_anomaly_detection():
    print("\n🧪 Тест 6: Обнаружение аномалий")
    sensor = NoisySensor(
        base_value=25.0,
        noise_level=1.0,
        seed=42
    )
    
    # Генерируем нормальные данные
    for _ in range(15):
        sensor.read()
    
    # Проверяем, что аномалий нет
    is_anomaly = sensor.detect_anomaly(threshold=3.0)
    assert not is_anomaly, "Ложное обнаружение аномалии"
    print("   ✅ Нормальные данные: аномалий нет")
    
    # Добавляем резкий выброс вручную
    sensor.reading_history.append(100.0)
    is_anomaly = sensor.detect_anomaly(threshold=3.0)
    assert is_anomaly, "Аномалия не обнаружена"
    print("   ✅ Выброс 100.0 обнаружен как аномалия")


if __name__ == "__main__":
    test_basic_reading()
    test_noisy_reading()
    test_drift()
    test_outliers()
    test_filtering()
    test_anomaly_detection()
    print("\n Все тесты сенсоров пройдены!")
