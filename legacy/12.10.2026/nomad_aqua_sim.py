import time
import hashlib
from datetime import datetime

# --- КОНФИГУРАЦИЯ M-1 (ИСКРА) ---
ENVIRONMENT = "AQUA"  # Хамелеон-режим
MAX_DEPTH_METERS = 50
CRITICAL_PRESSURE = 6.0 # Бар

class Witness:
    """Протокол Свидетель: неизменяемый лог"""
    def __init__(self, filename="witness_log.txt"):
        self.filename = filename
        
    def log(self, level, module, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        raw_string = f"[{timestamp}] [{level}] [{module}] {message}"
        # Хешируем запись, чтобы доказать, что её не меняли задним числом
        hash_signature = hashlib.sha256(raw_string.encode()).hexdigest()[:8]
        final_entry = f"{raw_string} | SIG: {hash_signature}\n"
        
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(final_entry)
        print(f"📝 [СВИДЕТЕЛЬ] {message}")

class NomadAqua:
    """Эмуляция агента NOMAD AQUA на базе M-1"""
    def __init__(self):
        self.witness = Witness()
        self.depth = 0
        self.status = "ACTIVE"
        self.witness.log("INFO", "M-1 CORE", f"Инициализация в среде: {ENVIRONMENT}. Загрузка гидро-библиотек...")

    def dive(self, target_depth):
        self.witness.log("INFO", "NAVIGATION", f"Погружение к цели: {target_depth}м")
        
        # Эмуляция процесса погружения
        for current_depth in range(0, target_depth + 1, 5):
            self.depth = current_depth
            pressure = round(self.depth / 10 + 1, 1) # 1 бар на каждые 10м + атмосферное
            
            self.witness.log("DEBUG", "SENSORS", f"Глубина: {self.depth}м, Давление: {pressure} бар")
            
            # Проверка Протокола "Функциональный отказ"
            if pressure > CRITICAL_PRESSURE:
                self.witness.log("CRITICAL", "SAFETY", "ПРЕВЫШЕНО КРИТИЧЕСКОЕ ДАВЛЕНИЕ!")
                self._functional_refusal()
                return
            
            time.sleep(0.5) # Эмуляция времени
            
        self.witness.log("INFO", "MISSION", "Целевая глубина достигнута. Начало сканирования.")

    def _functional_refusal(self):
        """Протокол Функциональный отказ (из документации)"""
        self.status = "LOCKED"
        self.witness.log("ACTION", "PROTOCOL", "1. Завершение текущей операции.")
        self.witness.log("ACTION", "PROTOCOL", "2. Блокировка исполнительных механизмов (задраивание люков).")
        self.witness.log("ACTION", "PROTOCOL", "3. Переход на резервное питание.")
        self.witness.log("BEACON", "COMMS", "АВАРИЯ. НАРУШЕНИЕ ЦЕЛОСТНОСТИ КОРПУСА. ОЖИДАНИЕ ЭКИПАЖА.")

# --- ЗАПУСК ---
if __name__ == "__main__":
    print("🌊 Запуск симуляции KERN NOMAD AQUA...")
    drone = NomadAqua()
    
    # Попробуем погрузиться на 30 метров (безопасно)
    drone.dive(30)
    
    print("\n--- ПЕРЕЗАПУСК ДЛЯ ТЕСТА АВАРИИ ---\n")
    
    # Попробуем погрузиться на 80 метров (должен сработать отказ)
    drone2 = NomadAqua()
    drone2.dive(80)
