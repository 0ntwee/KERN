"""Тесты для платформы NOMAD AQUA."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from platforms.nomad_aqua import NomadAqua


def test_successful_dive():
    print("🧪 Тест 1: Успешное погружение")
    config = {
        "token": "KEY-ALPHA-774",
        "hq_code": "HQ-9921-X",
        "hsm_id": "HSM-AQUA-M1-001",
        "max_depth": 50.0,
        "critical_pressure": 6.0
    }
    aqua = NomadAqua("AQUA-001", config)
    
    result = aqua.start_mission(30.0) # 30м = 4.0 бар (безопасно)
    assert result is True
    assert aqua.status == "ACTIVE"
    assert aqua.depth == 30.0
    print("   ✅ Погружение успешно, глубина 30м достигнута")


def test_emergency_trigger():
    print("\n🧪 Тест 2: Срабатывание аварийного протокола (превышение давления)")
    config = {
        "token": "KEY-ALPHA-774",
        "hq_code": "HQ-9921-X",
        "hsm_id": "HSM-AQUA-M1-001",
        "max_depth": 50.0,
        "critical_pressure": 6.0
    }
    aqua = NomadAqua("AQUA-002", config)
    
    result = aqua.start_mission(80.0) # 80м = 9.0 бар (авария на 55м / 6.5 бар)
    assert result is False
    assert aqua.status == "LOCKED"
    
    # Проверяем, что в Свидетеле есть записи о функциональном отказе
    entries = aqua.witness.get_entries(level="ACTION")
    assert len(entries) >= 3
    assert any("Блокировка всех исполнительных механизмов" in e["message"] for e in entries)
    print("   ✅ Авария корректно обработана, платформа заблокирована")


def test_rescue_procedure():
    print("\n🧪 Тест 3: Процедура спасения (Three Keys)")
    config = {
        "token": "KEY-ALPHA-774",
        "hq_code": "HQ-9921-X",
        "hsm_id": "HSM-AQUA-M1-001",
        "max_depth": 50.0,
        "critical_pressure": 6.0
    }
    aqua = NomadAqua("AQUA-003", config)
    
    # Сначала вызываем аварию
    aqua.start_mission(80.0)
    assert aqua.status == "LOCKED"
    
    # Пробуем спасти с неправильными ключами
    rescue_fail = aqua.attempt_rescue("WRONG", "WRONG", "WRONG")
    assert rescue_fail is False
    assert aqua.status == "LOCKED"
    print("   ✅ Неавторизованное спасение отклонено")
    
    # Пробуем спасти с правильными ключами
    rescue_success = aqua.attempt_rescue("KEY-ALPHA-774", "HQ-9921-X", "HSM-AQUA-M1-001")
    assert rescue_success is True
    assert aqua.status == "IDLE"
    
    entries = aqua.witness.get_entries(level="MISSION")
    assert any("готова к всплытию" in e["message"] for e in entries)
    print("   ✅ Авторизованное спасение успешно, платформа разблокирована")


if __name__ == "__main__":
    test_successful_dive()
    test_emergency_trigger()
    test_rescue_procedure()
    print("\n🎉 Все тесты NOMAD AQUA пройдены!")
