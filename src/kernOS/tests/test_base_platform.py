"""Тесты для базового класса платформы."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from platforms.base import BasePlatform


class MockPlatform(BasePlatform):
    """Тестовая платформа для проверки базового класса."""
    def start_mission(self, target: str) -> bool:
        self.witness.log("MISSION", "TEST", f"Запуск миссии к цели: {target}")
        self.status = "ACTIVE"
        return True
    
    def handle_emergency(self, reason: str) -> None:
        self.witness.log("CRITICAL", "SAFETY", f"Авария: {reason}")
        self.status = "LOCKED"


def test_platform_init():
    print("🧪 Тест 1: Инициализация платформы")
    config = {
        "token": "KEY-TEST-001",
        "hq_code": "HQ-TEST-X",
        "hsm_id": "HSM-TEST-001"
    }
    platform = MockPlatform("TEST-001", "TEST_ENV", config)
    
    status = platform.get_status()
    assert status["id"] == "TEST-001"
    assert status["environment"] == "TEST_ENV"
    assert status["status"] == "IDLE"
    print("   ✅ Платформа инициализирована корректно")


def test_platform_mission():
    print("\n🧪 Тест 2: Запуск миссии")
    config = {
        "token": "KEY-TEST-001",
        "hq_code": "HQ-TEST-X",
        "hsm_id": "HSM-TEST-001"
    }
    platform = MockPlatform("TEST-002", "TEST_ENV", config)
    
    result = platform.start_mission("Цель А")
    assert result is True
    assert platform.status == "ACTIVE"
    print("   ✅ Миссия запущена, статус изменён на ACTIVE")


def test_platform_emergency():
    print("\n🧪 Тест 3: Обработка аварии")
    config = {
        "token": "KEY-TEST-001",
        "hq_code": "HQ-TEST-X",
        "hsm_id": "HSM-TEST-001"
    }
    platform = MockPlatform("TEST-003", "TEST_ENV", config)
    platform.witness.clear() # Очищаем журнал перед тестом
    
    platform.handle_emergency("Превышение давления")
    assert platform.status == "LOCKED"
    
    entries = platform.witness.get_entries(level="CRITICAL")
    assert len(entries) == 1
    assert "Превышение давления" in entries[0]["message"]
    print("   ✅ Авария обработана, платформа заблокирована")


if __name__ == "__main__":
    test_platform_init()
    test_platform_mission()
    test_platform_emergency()
    print("\n🎉 Все тесты BasePlatform пройдены!")
