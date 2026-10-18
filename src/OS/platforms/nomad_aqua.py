"""
Платформа NOMAD AQUA (M-1 в подводной оболочке) с реальными сенсорами.
"""
from platforms.base import BasePlatform
from services.sensors import NoisySensor


class NomadAqua(BasePlatform):
    def __init__(self, platform_id: str, config: dict):
        super().__init__(platform_id, environment="AQUA", config=config)
        
        self.depth = 0.0
        self.max_depth = config.get("max_depth", 50.0)
        self.critical_pressure = config.get("critical_pressure", 6.0)
        
        # Инициализируем шумный датчик давления
        # Базовое значение 1.0 (атмосферное давление на поверхности)
        self.pressure_sensor = NoisySensor(
            base_value=1.0,
            noise_level=0.05,       # Небольшой шум
            drift_rate=0.002,       # Медленный дрейф калибровки
            outlier_probability=0.05, # 5% шанс глюка
            outlier_magnitude=1.5,
            seed=42
        )
        
        self.witness.log("INFO", "AQUA_CORE", f"Загрузка гидро-библиотек. Инициализация шумных сенсоров.")

    def start_mission(self, target_depth: float) -> bool:
        if self.status == "LOCKED":
            self.witness.log("WARNING", "AQUA_CORE", "Миссия отклонена: платформа заблокирована")
            return False
            
        self.witness.log("MISSION", "AQUA_NAV", f"Начало погружения к цели: {target_depth}м")
        self.status = "ACTIVE"
        
        for current_depth in range(0, int(target_depth) + 1, 5):
            self.depth = float(current_depth)
            
            # Обновляем базовое значение сенсора согласно физике (1 бар на 10м)
            theoretical_pressure = (self.depth / 10.0) + 1.0
            self.pressure_sensor.base_value = theoretical_pressure
            
            # Снимаем "грязное" показание с сенсора
            measured_pressure = self.pressure_sensor.read()
            
            # Проверяем на аномалии (глюки сенсора)
            if self.pressure_sensor.detect_anomaly(threshold=2.5):
                self.witness.log("WARNING", "AQUA_SENSORS", 
                               f"Аномалия сенсора! Теория: {theoretical_pressure:.2f}, Измерено: {measured_pressure:.2f}")
            
            self.witness.log("DEBUG", "AQUA_SENSORS", 
                           f"Глубина: {self.depth}м | Теория: {theoretical_pressure:.2f} бар | Измерено: {measured_pressure:.2f} бар")
            
            # Авария срабатывает на РЕАЛЬНОЕ измеренное давление, а не на идеальное
            if measured_pressure > self.critical_pressure:
                self.handle_emergency(f"Превышено критическое давление по данным сенсора ({measured_pressure:.2f} > {self.critical_pressure})")
                return False
                
        self.witness.log("MISSION", "AQUA_NAV", "Целевая глубина достигнута.")
        return True

    def handle_emergency(self, reason: str) -> None:
        self.status = "LOCKED"
        self.witness.log("CRITICAL", "SAFETY", f"АВАРИЯ: {reason}")
        self.witness.log("ACTION", "PROTOCOL", "1. Завершение операции.")
        self.witness.log("ACTION", "PROTOCOL", "2. Блокировка всех исполнительных механизмов (задраивание люков).")
        self.witness.log("ACTION", "PROTOCOL", "3. Переход на резервное питание.")
        self.witness.log("BEACON", "COMMS", "АВАРИЯ. ОЖИДАНИЕ ЭКИПАЖА.")

    def attempt_rescue(self, token: str, hq_code: str, hsm_id: str) -> bool:
        self.witness.log("INFO", "RESCUE", "Инициализация процедуры восстановления.")
        success = self.unlock_with_three_keys("СНЯТИЕ БЛОКИРОВКИ", token, hq_code, hsm_id)
        if success:
            self.status = "IDLE"
            self.witness.log("ACTION", "PROTOCOL", "ЭНЕРГЕТИКА: Переключение на основное питание.")
            self.witness.log("MISSION", "STATUS", "Платформа готова к всплытию.")
        return success
