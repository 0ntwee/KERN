"""
Протокол «Три Ключа» — многофакторная аутентификация для критических действий.
Требует одновременного совпадения: физического токена, кода из штаба и HSM-ID платформы.
"""
from typing import Optional
from .witness import Witness


class ThreeKeysAuth:
    """
    Менеджер авторизации по архитектуре "Трёх Ключей".
    """
    def __init__(self, witness: Witness, expected_token: str, expected_hq_code: str, expected_hsm_id: str):
        """
        Args:
            witness: Экземпляр протокола «Свидетель» для логирования.
            expected_token: Ожидаемый физический токен инженера.
            expected_hq_code: Ожидаемый одноразовый код из штаба.
            expected_hsm_id: Ожидаемый аппаратный ID платформы (HSM).
        """
        self.witness = witness
        self.expected_token = expected_token
        self.expected_hq_code = expected_hq_code
        self.expected_hsm_id = expected_hsm_id

    def verify(self, provided_token: str, provided_hq_code: str, provided_hsm_id: str, action_name: str = "КРИТИЧЕСКОЕ ДЕЙСТВИЕ") -> bool:
        """
        Проверяет совпадение всех трёх ключей.
        
        Returns:
            True, если авторизация успешна, иначе False.
        """
        token_match = (provided_token.strip().upper() == self.expected_token)
        hq_match = (provided_hq_code.strip().upper() == self.expected_hq_code)
        hsm_match = (provided_hsm_id.strip().upper() == self.expected_hsm_id)

        if token_match and hq_match and hsm_match:
            self.witness.log("AUTH", "THREE_KEYS", f"Авторизация успешна. Совпадение всех 3-х ключей для: {action_name}")
            self.witness.log("ACTION", "PROTOCOL", f"ДОСТУП РАЗРЕШЁН: {action_name} выполнено.")
            return True
        else:
            failed_keys = []
            if not token_match: failed_keys.append("Токен")
            if not hq_match: failed_keys.append("Код штаба")
            if not hsm_match: failed_keys.append("HSM-ID")
            
            self.witness.log("SECURITY", "THREE_KEYS", f"ОШИБКА АВТОРИЗАЦИИ: Несовпадение ключей ({', '.join(failed_keys)}) при попытке: {action_name}")
            self.witness.log("BEACON", "PROTOCOL", "Блокировка сохранена. Увеличение интервала трансляции маяка.")
            return False
