"""
Сервис «Ночной Дозор» (night_cycle.py).
Проводит самодиагностику системы в режиме ожидания.
Проверяет целостность журнала, состояние платформы и ресурсы.
"""
from typing import Optional
from core.witness import Witness


class NightCycle:
    """
    Фоновый сервис самодиагностики.
    Запускается в периоды простоя (IDLE) для проверки «здоровья» системы.
    """
    
    def __init__(self, witness: Witness, platform_id: str = "UNKNOWN"):
        self.witness = witness
        self.platform_id = platform_id
        self.checks_performed = 0
        self.checks_passed = 0
        self.checks_failed = 0
    
    def run_diagnostics(self) -> dict:
        """
        Запуск полного цикла самодиагностики.
        
        Returns:
            Словарь с результатами: {'status': 'OK'|'WARNING'|'CRITICAL', 'details': {...}}
        """
        self.witness.log("INFO", "NIGHT_CYCLE", f"=== Начало цикла самодиагностики для {self.platform_id} ===")
        
        self.checks_performed = 0
        self.checks_passed = 0
        self.checks_failed = 0
        
        # 1. Проверка целостности журнала «Свидетель»
        witness_ok = self._check_witness_integrity()
        
        # 2. Проверка ресурсов (эмуляция)
        resources_ok = self._check_resources()
        
        # 3. Проверка состояния платформы (эмуляция)
        platform_ok = self._check_platform_state()
        
        # Итоговый статус
        if self.checks_failed > 0:
            overall_status = "CRITICAL"
        elif witness_ok and resources_ok and platform_ok:
            overall_status = "OK"
        else:
            overall_status = "WARNING"
        
        self.witness.log(
            "INFO", "NIGHT_CYCLE",
            f"=== Цикл завершён. Статус: {overall_status}. "
            f"Проверок: {self.checks_performed}, пройдено: {self.checks_passed}, "
            f"провалено: {self.checks_failed} ==="
        )
        
        return {
            "status": overall_status,
            "checks_performed": self.checks_performed,
            "checks_passed": self.checks_passed,
            "checks_failed": self.checks_failed,
            "witness_integrity": witness_ok,
            "resources_ok": resources_ok,
            "platform_ok": platform_ok
        }
    
    def _check_witness_integrity(self) -> bool:
        """Проверка целостности журнала «Свидетель»."""
        self.checks_performed += 1
        is_valid, issues = self.witness.verify()
        
        if is_valid:
            self.checks_passed += 1
            self.witness.log("DEBUG", "NIGHT_CYCLE", "✓ Целостность журнала подтверждена")
            return True
        else:
            self.checks_failed += 1
            self.witness.log("CRITICAL", "NIGHT_CYCLE", f"✗ Нарушена целостность журнала! Проблем: {len(issues)}")
            for issue in issues[:3]:  # Логируем первые 3 проблемы
                self.witness.log("CRITICAL", "NIGHT_CYCLE", f"  → {issue}")
            return False
    
    def _check_resources(self) -> bool:
        """Проверка ресурсов системы (эмуляция)."""
        self.checks_performed += 1
        
        # Эмуляция проверки памяти и хранилища
        # В реальности здесь были бы psutil, os.statvfs и т.д.
        simulated_memory_usage = 42  # %
        simulated_storage_usage = 67  # %
        
        memory_ok = simulated_memory_usage < 90
        storage_ok = simulated_storage_usage < 95
        
        self.witness.log(
            "DEBUG", "NIGHT_CYCLE",
            f"Ресурсы: память {simulated_memory_usage}%, хранилище {simulated_storage_usage}%"
        )
        
        if memory_ok and storage_ok:
            self.checks_passed += 1
            self.witness.log("DEBUG", "NIGHT_CYCLE", "✓ Ресурсы в норме")
            return True
        else:
            self.checks_failed += 1
            self.witness.log("WARNING", "NIGHT_CYCLE", "✗ Ресурсы на исходе!")
            return False
    
    def _check_platform_state(self) -> bool:
        """Проверка состояния платформы (эмуляция)."""
        self.checks_performed += 1
        
        # Эмуляция проверки сенсоров и исполнительных механизмов
        # В реальности здесь были бы проверки IMU, температуры, напряжения и т.д.
        simulated_sensors_ok = True
        simulated_actuators_ok = True
        
        if simulated_sensors_ok and simulated_actuators_ok:
            self.checks_passed += 1
            self.witness.log("DEBUG", "NIGHT_CYCLE", "✓ Сенсоры и исполнительные механизмы в норме")
            return True
        else:
            self.checks_failed += 1
            self.witness.log("WARNING", "NIGHT_CYCLE", "✗ Обнаружены проблемы с сенсорами/приводами")
            return False
