"""
Базовый класс платформы KERN.
Определяет общий интерфейс для всех платформ и подключает базовые сервисы.
"""
from abc import ABC, abstractmethod
from typing import Optional
from core.witness import Witness
from core.three_keys import ThreeKeysAuth
from services.night_cycle import NightCycle


class BasePlatform(ABC):
    def __init__(self, platform_id: str, environment: str, config: dict):
        self.platform_id = platform_id
        self.environment = environment
        self.config = config
        
        # Инициализация протоколов и сервисов
        self.witness = Witness(f"witness_{platform_id}.txt")
        self.auth = ThreeKeysAuth(
            witness=self.witness,
            expected_token=config.get("token", ""),
            expected_hq_code=config.get("hq_code", ""),
            expected_hsm_id=config.get("hsm_id", platform_id)
        )
        self.night_cycle = NightCycle(witness=self.witness, platform_id=platform_id)
        
        self.status = "IDLE"
        self.witness.log("INFO", "PLATFORM", f"Инициализация платформы {platform_id} в среде {environment}")
    
    @abstractmethod
    def start_mission(self, target: str) -> bool:
        pass
    
    @abstractmethod
    def handle_emergency(self, reason: str) -> None:
        pass
    
    def unlock_with_three_keys(self, action: str, token: str, hq_code: str, hsm_id: str) -> bool:
        return self.auth.verify(token, hq_code, hsm_id, action)
    
    def enter_idle_mode(self) -> dict:
        """Переход в режим ожидания и запуск «Ночного Дозора»."""
        self.status = "IDLE"
        self.witness.log("INFO", "PLATFORM", "Переход в режим ожидания (IDLE). Запуск самодиагностики...")
        return self.night_cycle.run_diagnostics()
    
    def get_status(self) -> dict:
        return {"id": self.platform_id, "environment": self.environment, "status": self.status}
