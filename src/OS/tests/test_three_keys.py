"""Tests for the Three Keys protocol."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.witness import Witness
from core.three_keys import ThreeKeysAuth


def test_successful_auth():
    print("🧪 Тест 1: Успешная авторизация")
    witness = Witness("test_auth_log.txt")
    witness.clear()
    
    auth = ThreeKeysAuth(
        witness=witness,
        expected_token="KEY-ALPHA-774",
        expected_hq_code="HQ-9921-X",
        expected_hsm_id="HSM-AQUA-M1-001"
    )
    
    result = auth.verify("KEY-ALPHA-774", "HQ-9921-X", "HSM-AQUA-M1-001", "РАЗБЛОКИРОВКА МЕХАНИЗМОВ")
    assert result is True, "Ожидался успешный результат"
    
    entries = witness.get_entries(level="AUTH")
    assert len(entries) == 1
    assert "Совпадение всех 3-х ключей" in entries[0]["message"]
    print("   ✅ Авторизация прошла успешно, записи в журнале Witness корректны")


def test_failed_auth():
    print("\n🧪 Тест 2: Ошибка авторизации (неверный токен и код)")
    witness = Witness("test_auth_log.txt")
    witness.clear()
    
    auth = ThreeKeysAuth(
        witness=witness,
        expected_token="KEY-ALPHA-774",
        expected_hq_code="HQ-9921-X",
        expected_hsm_id="HSM-AQUA-M1-001"
    )
    
    result = auth.verify("WRONG-TOKEN", "1234", "HSM-AQUA-M1-001", "СМЕНА ПРОШИВКИ")
    assert result is False, "Ожидался отказ в доступе"
    
    entries = witness.get_entries(level="SECURITY")
    assert len(entries) == 1
    assert "ОШИБКА АВТОРИЗАЦИИ" in entries[0]["message"]
    print("   ✅ Ошибка авторизации корректно обработана и зафиксирована")


if __name__ == "__main__":
    test_successful_auth()
    test_failed_auth()
    print("\n🎉 Все тесты ThreeKeys пройдены!")
