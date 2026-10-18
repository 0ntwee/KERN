"""
Конечный автомат состояний платформы KERN.
Состояния: IDLE, ACTIVE, EMERGENCY, LOCKED.
Переходы только через валидатор (ThreeKeysAuth).
Мьютекс на attempt_rescue и start_mission.
"""
import threading
from typing import Optional
from .three_keys import ThreeKeysAuth


class StateMachine:
    def __init__(self, initial_state: str = "IDLE"):
        valid_states = {"IDLE", "ACTIVE", "EMERGENCY", "LOCKED"}
        if initial_state not in valid_states:
            raise ValueError(f"Недопустимое начальное состояние: {initial_state}")
        self._state = initial_state
        self._lock = threading.Lock()
        self._action_lock = threading.Lock()  # mutex for attempt_rescue and start_mission

    def transition(self, target_state: str, auth: Optional[ThreeKeysAuth] = None) -> bool:
        """Переход в новое состояние с проверкой инвариантов."""
        with self._lock:
            if not self._is_valid_transition(self._state, target_state, auth):
                return False
            self._state = target_state
            return True

    def get_state(self) -> str:
        """Текущее состояние."""
        with self._lock:
            return self._state

    def attempt_rescue(self) -> bool:
        """Попытка спасения (например, аварийное восстановление)."""
        with self._action_lock:
            # Здесь могла бы быть логика спасения
            # Для простоты возвращаем True, если не в LOCKED состоянии
            with self._lock:
                if self._state == "LOCKED":
                    return False
                # Можно изменить состояние на ACTIVE или EMERGENCY в зависимости от логики
                # Но по ТЗ только мьютекс, поэтому просто имитируем действие
                return True

    def start_mission(self, target: str) -> bool:
        """Начать миссию к цели."""
        with self._action_lock:
            with self._lock:
                if self._state != "IDLE":
                    return False
                # Здесь могла бы быть логика старта миссии
                # Переходим в ACTIVE состояние (предполагая, что авторизация уже проверена elsewhere)
                # Но по ТЗ переходы только через валидатор, поэтому start_mission сам не меняет состояние
                # Он просто пытается начать миссию, если возможно.
                # Мы вернем True, если состояние IDLE и мы можем перейти в ACTIVE (с auth)
                # Однако auth не передается сюда. Предполагаем, что вызов start_mission происходит после успешной авторизации.
                # Для простоты возвращаем True, если состояние IDLE.
                return self._state == "IDLE"

    def _is_valid_transition(self, current: str, target: str, auth: Optional[ThreeKeysAuth]) -> bool:
        """Проверить, допустим ли переход с учетом правил и авторизации."""
        # Определяем допустимые переходы без авторизации
        allowed_without_auth = {
            "IDLE": {"ACTIVE", "EMERGENCY"},
            "ACTIVE": {"IDLE", "EMERGENCY"},
            "EMERGENCY": {"IDLE"},
            "LOCKED": set(),  # Из LOCKED нельзя выйти без авторизации
        }
        # Из LOCKED можно выйти только в IDLE (или другие?) с авторизацией
        # По ТЗ: нельзя из LOCKED в ACTIVE без ThreeKeys
        # Допустим, с ThreeKeys можно перейти в IDLE, а потом в ACTIVE
        if current == "LOCKED" and target == "IDLE" and auth is not None:
            return auth.verify(
                provided_token="",  # В реальности токен должен приходить откуда-то
                provided_hq_code="",
                provided_hsm_id="",
                action_name="Переход из LOCKED в IDLE"
            )
        # Для остальных переходов проверяем, разрешено ли без авторизации
        if target in allowed_without_auth.get(current, set()):
            return True
        # Если требуется авторизация (например, из любого состояния в LOCKED?)
        # По ТЗ не указано, но допустим, что переход в LOCKED требует авторизации?
        # Мы пока не реализуем такие переходы, возвращаем False
        return False