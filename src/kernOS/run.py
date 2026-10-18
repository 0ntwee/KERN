"""
Точка входа в симуляцию kernOS.
Демонстрирует "Хамелеон-эффект": одно ядро работает в разных средах.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from platforms.nomad_aqua import NomadAqua
from platforms.nomad_arctos import NomadArctos


def run_platform_demo(platform, name, mission_func, mission_args, rescue_keys):
    """Универсальная демонстрация жизненного цикла платформы."""
    print(f"\n{'=' * 60}")
    print(f" 🌍 ДЕМОНСТРАЦИЯ: {name}")
    print(f"{'=' * 60}")
    
    print(f"\n[1/4] Инициализация платформы {platform.platform_id}...")
    print(f"    Среда: {platform.environment}")
    
    print(f"\n[2/4] Запуск миссии...")
    mission_func(*mission_args)
    print(f"    → Статус: {platform.status}")
    
    print(f"\n[3/4] Попытка несанкционированной разблокировки...")
    platform.attempt_rescue("FAKE", "0000", "FAKE")
    print(f"    → Статус: {platform.status}")
    
    print(f"\n[4/4] Легитимное восстановление...")
    platform.attempt_rescue(*rescue_keys)
    print(f"    → Статус: {platform.status}")
    
    print(f"\n[5/5] Переход в режим ожидания и самодиагностика...")
    diag = platform.enter_idle_mode()
    print(f"    → Результат: {diag['status']}")
    
    return platform


def main():
    print("=" * 60)
    print(" 🦎 KERN OS :: ДЕМОНСТРАЦИЯ «ХАМЕЛЕОН-ЭФФЕКТА»")
    print(" Одно ядро (Witness + ThreeKeys + NightCycle) работает")
    print(" в совершенно разных средах: вода и арктика.")
    print("=" * 60)
    
    # === NOMAD AQUA (Подводная среда) ===
    aqua_config = {
        "token": "KEY-ALPHA-774",
        "hq_code": "HQ-9921-X",
        "hsm_id": "HSM-AQUA-M1-001",
        "max_depth": 50.0,
        "critical_pressure": 6.0
    }
    aqua = NomadAqua("AQUA-DEMO-01", aqua_config)
    run_platform_demo(
        aqua, "NOMAD AQUA (Подводная среда)",
        aqua.start_mission, (80.0,),  # Попытка погрузиться на 80м
        ("KEY-ALPHA-774", "HQ-9921-X", "HSM-AQUA-M1-001")
    )
    
    # === NOMAD ARCTOS (Арктическая среда) ===
    arctos_config = {
        "token": "KEY-BETA-885",
        "hq_code": "HQ-ARCTOS-Y",
        "hsm_id": "HSM-ARCTOS-M1-001",
        "critical_temp": -50.0
    }
    arctos = NomadArctos("ARCTOS-DEMO-01", arctos_config)
    run_platform_demo(
        arctos, "NOMAD ARCTOS (Арктическая среда)",
        arctos.start_mission, (8.0,),  # 8 часов патрулирования
        ("KEY-BETA-885", "HQ-ARCTOS-Y", "HSM-ARCTOS-M1-001")
    )
    
    # === ФИНАЛЬНОЕ СРАВНЕНИЕ ===
    print(f"\n{'=' * 60}")
    print(" 📊 СРАВНЕНИЕ ПЛАТФОРМ")
    print(f"{'=' * 60}")
    print(f"\nОбе платформы используют:")
    print(f"  ✓ Протокол «Свидетель» (неизменяемый журнал)")
    print(f"  ✓ Архитектуру «Три Ключа» (многофакторная защита)")
    print(f"  ✓ Сервис «Ночной Дозор» (самодиагностика)")
    print(f"\nНо работают в разных средах:")
    print(f"  • AQUA: давление, глубина, подводное сканирование")
    print(f"  • ARCTOS: температура, ветер, обледенение")
    print(f"\n✅ Хамелеон-эффект доказан: одно ядро — разные оболочки.")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
