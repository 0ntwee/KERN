"""
Платформа NOMAD ARCTOS (M-1 в арктической оболочке).
Наследует базовые протоколы защиты и добавляет арктическую специфику.
"""
from platforms.base import BasePlatform


class NomadArctos(BasePlatform):
    """
    Арктический модуль для работы в условиях экстремального холода, льда и снега.
    """
    def __init__(self, platform_id: str, config: dict):
        super().__init__(platform_id, environment="ARCTOS", config=config)
        
        # Специфичные параметры ARCTOS
        self.temperature = 0.0  # Текущая температура (°C)
        self.critical_temp = config.get("critical_temp", -50.0)  # Критическая температура
        self.wind_speed = 0.0  # Скорость ветра (м/с)
        self.ice_level = 0  # Уровень обледенения (0-100%)
        
        self.witness.log("INFO", "ARCTOS_CORE", 
                        f"Загрузка арктических библиотек. Критическая температура: {self.critical_temp}°C")

    def start_mission(self, patrol_duration_hours: float) -> bool:
        """
        Запуск патрульной миссии в арктических условиях.
        """
        if self.status == "LOCKED":
            self.witness.log("WARNING", "ARCTOS_CORE", "Миссия отклонена: платформа заблокирована")
            return False
        
        self.witness.log("MISSION", "ARCTOS_NAV", 
                        f"Начало патрулирования. Длительность: {patrol_duration_hours}ч")
        self.status = "ACTIVE"
        
        # Эмуляция ухудшения условий со временем
        for hour in range(1, int(patrol_duration_hours) + 1):
            # Температура падает, ветер усиливается
            self.temperature = -20.0 - (hour * 5.0)  # Падает на 5°C каждый час
            self.wind_speed = 10.0 + (hour * 3.0)  # Ветер усиливается
            self.ice_level = min(100, hour * 15)  # Обледенение растёт
            
            self.witness.log("DEBUG", "ARCTOS_SENSORS", 
                           f"Час {hour}: t={self.temperature}°C, ветер={self.wind_speed}м/с, лёд={self.ice_level}%")
            
            # Проверка на аварию
            if self.temperature < self.critical_temp:
                self.handle_emergency(
                    f"Критическое переохлаждение: {self.temperature}°C < {self.critical_temp}°C"
                )
                return False
            
            # Дополнительная проверка: обледенение
            if self.ice_level > 80:
                self.witness.log("WARNING", "ARCTOS_SENSORS", 
                               f"Критическое обледенение: {self.ice_level}%")
        
        self.witness.log("MISSION", "ARCTOS_NAV", "Патрулирование завершено успешно.")
        return True

    def handle_emergency(self, reason: str) -> None:
        """
        Реализация Протокола №7 для арктических условий.
        """
        self.status = "LOCKED"
        self.witness.log("CRITICAL", "SAFETY", f"АВАРИЯ: {reason}")
        
        # Специфичные действия для арктической платформы
        self.witness.log("ACTION", "PROTOCOL", "1. Завершение патрулирования.")
        self.witness.log("ACTION", "PROTOCOL", "2. Активация системы обогрева критических узлов.")
        self.witness.log("ACTION", "PROTOCOL", "3. Блокировка подвижных механизмов (предотвращение обледенения).")
        self.witness.log("ACTION", "PROTOCOL", "4. Переход на резервное питание с подогревом.")
        self.witness.log("BEACON", "COMMS", 
                        "АВАРИЯ. ПРИЧИНА: ЭКСТРЕМАЛЬНЫЕ УСЛОВИЯ. ОЖИДАНИЕ ЭВАКУАЦИИ.")

    def attempt_rescue(self, token: str, hq_code: str, hsm_id: str) -> bool:
        """Попытка разблокировки через архитектуру Трёх Ключей."""
        self.witness.log("INFO", "RESCUE", "Инициализация процедуры эвакуации.")
        
        success = self.unlock_with_three_keys(
            action="СНЯТИЕ БЛОКИРОВКИ И ПОДГОТОВКА К ЭВАКУАЦИИ",
            token=token,
            hq_code=hq_code,
            hsm_id=hsm_id
        )
        
        if success:
            self.status = "IDLE"
            self.witness.log("ACTION", "PROTOCOL", "ЭНЕРГЕТИКА: Переключение на основное питание.")
            self.witness.log("ACTION", "PROTOCOL", "ОБОГРЕВ: Деактивация аварийного обогрева.")
            self.witness.log("MISSION", "STATUS", 
                           "Платформа NOMAD ARCTOS готова к транспортировке на базу.")
        
        return success
    
    def get_environment_status(self) -> dict:
        """Возвращает текущие условия среды."""
        return {
            "temperature": self.temperature,
            "wind_speed": self.wind_speed,
            "ice_level": self.ice_level
        }
