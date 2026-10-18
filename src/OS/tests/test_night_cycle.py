"""Тесты для сервиса «Ночной Дозор»."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.witness import Witness
from services.night_cycle import NightCycle


def test_normal_diagnostics():
    print("🧪 Тест 1: Нормальная диагностика")
    witness = Witness("test_night_log.txt")
    witness.clear()
    
    # Заполняем журнал корректными записями
    witness.log("INFO", "TEST", "Тестовая запись 1")
    witness.log("INFO", "TEST", "Тестовая запись 2")
    
    night = NightCycle(witness, platform_id="TEST-PLATFORM-01")
    result = night.run_diagnostics()
    
    assert result["status"] == "OK"
    assert result["checks_passed"] == 3
    assert result["checks_failed"] == 0
    assert result["witness_integrity"] is True
    print(f"   ✅ Статус: {result['status']}, проверок пройдено: {result['checks_passed']}")


def test_compromised_witness():
    print("\n🧪 Тест 2: Диагностика при повреждённом журнале")
    witness = Witness("test_night_log2.txt")
    witness.clear()
    
    witness.log("INFO", "TEST", "Запись 1")
    witness.log("CRITICAL", "TEST", "Запись 2")
    
    # Подделываем журнал
    with open("test_night_log2.txt", "r", encoding="utf-8") as f:
        content = f.read()
    content = content.replace("Запись 1", "ПОДДЕЛКА")
    with open("test_night_log2.txt", "w", encoding="utf-8") as f:
        f.write(content)
    
    night = NightCycle(witness, platform_id="TEST-PLATFORM-02")
    result = night.run_diagnostics()
    
    assert result["status"] == "CRITICAL"
    assert result["checks_failed"] >= 1
    assert result["witness_integrity"] is False
    print(f"   ✅ Статус: {result['status']}, обнаружено проблем: {result['checks_failed']}")


if __name__ == "__main__":
    test_normal_diagnostics()
    test_compromised_witness()
    print("\n🎉 Все тесты NightCycle пройдены!")
