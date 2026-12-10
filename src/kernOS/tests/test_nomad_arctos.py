"""Тесты для платформы NOMAD ARCTOS."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from platforms.nomad_arctos import NomadArctos


def test_successful_patrol():
    print("🧪 Тест 1: Успешное патрулирование (умеренные условия)")
    config = {
        "token": "KEY-BETA-885",
        "hq_code": "HQ-ARCTOS-Y",
        "hsm_id": "HSM-ARCTOS-M1-001",
        "critical_temp": -50.0
    }
    arctos = NomadArctos("ARCTOS-001", config)
    
    # 3 часа патрулирования (температура упадёт до -35°C, что безопасно)
    result = arctos.start_mission(3.0)
    assert result is True
    assert arctos.status == "ACTIVE"
    assert arctos.temperature == -35.0
    print(f"   ✅ Патрулирование успешно, температура: {arctos.temperature}°C")


def test_emergency_hypothermia():
    print("\n🧪 Тест 2: Авария из-за переохлаждения")
    config = {
        "token": "KEY-BETA-885",
        "hq_code": "HQ-ARCTOS-Y",
        "hsm_id": "HSM-ARCTOS-M1-001",
        "critical_temp": -50.0
    }
    arctos = NomadArctos("ARCTOS-002", config)
    
    # 8 часов (температура упадёт до -60°C, авария на 7-м часу при -55°C)
    result = arctos.start_mission(8.0)
    assert result is False
    assert arctos.status == "LOCKED"
    
    entries = arctos.witness.get_entries(level="ACTION")
    assert any("Активация системы обогрева" in e["message"] for e in entries)
    print(f"   ✅ Авария корректно обработана при t={arctos.temperature}°C")


def test_rescue_procedure():
    print("\n🧪 Тест 3: Процедура эвакуации (Three Keys)")
    config = {
        "token": "KEY-BETA-885",
        "hq_code": "HQ-ARCTOS-Y",
        "hsm_id": "HSM-ARCTOS-M1-001",
        "critical_temp": -50.0
    }
    arctos = NomadArctos("ARCTOS-003", config)
    
    # Вызываем аварию
    arctos.start_mission(8.0)
    assert arctos.status == "LOCKED"
    
    # Неавторизованная попытка
    rescue_fail = arctos.attempt_rescue("WRONG", "WRONG", "WRONG")
    assert rescue_fail is False
    print("   ✅ Неавторизованная эвакуация отклонена")
    
    # Авторизованная эвакуация
    rescue_success = arctos.attempt_rescue("KEY-BETA-885", "HQ-ARCTOS-Y", "HSM-ARCTOS-M1-001")
    assert rescue_success is True
    assert arctos.status == "IDLE"
    
    entries = arctos.witness.get_entries(level="MISSION")
    assert any("готова к транспортировке" in e["message"] for e in entries)
    print("   ✅ Авторизованная эвакуация успешна")


if __name__ == "__main__":
    test_successful_patrol()
    test_emergency_hypothermia()
    test_rescue_procedure()
    print("\n🎉 Все тесты NOMAD ARCTOS пройдены!")
