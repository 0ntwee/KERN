#!/usr/bin/env python3
"""
KERN OS CLI — интерфейс командной строки для управления платформами.
Поддерживает как интерактивный режим (оболочка), так и одиночные команды.
"""
import argparse
import cmd
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from platforms.nomad_aqua import NomadAqua
from platforms.nomad_arctos import NomadArctos

# --- КОНФИГУРАЦИЯ ---
PLATFORM_CONFIGS = {
    "aqua": {
        "class": NomadAqua,
        "config": {
            "token": "KEY-ALPHA-774",
            "hq_code": "HQ-9921-X",
            "hsm_id": "HSM-AQUA-M1-001",
            "max_depth": 50.0,
            "critical_pressure": 6.0
        }
    },
    "arctos": {
        "class": NomadArctos,
        "config": {
            "token": "KEY-BETA-885",
            "hq_code": "HQ-ARCTOS-Y",
            "hsm_id": "HSM-ARCTOS-M1-001",
            "critical_temp": -50.0
        }
    }
}

def get_platform(platform_name: str):
    if platform_name not in PLATFORM_CONFIGS:
        print(f"❌ Неизвестная платформа: {platform_name}. Доступные: {', '.join(PLATFORM_CONFIGS.keys())}")
        return None
    platform_info = PLATFORM_CONFIGS[platform_name]
    platform_id = f"{platform_name.upper()}-CLI-01"
    return platform_info["class"](platform_id, platform_info["config"])

# --- ЛОГИКА КОМАНД ---
def execute_status(platform_name):
    platform = get_platform(platform_name)
    if not platform: return
    status = platform.get_status()
    print(f"\n📊 Статус платформы: {status['id']}")
    print(f"   Среда: {status['environment']}")
    print(f"   Состояние: {status['status']}")
    entries = platform.witness.get_entries()
    if entries:
        print(f"\n Последние события:")
        for entry in entries[-5:]:
            print(f"   [{entry['level']:<8}] {entry['message']}")

def execute_mission(platform_name, depth=None, hours=None):
    platform = get_platform(platform_name)
    if not platform: return
    if platform_name == "aqua":
        d = depth if depth else 30.0
        print(f"\n🌊 Запуск миссии NOMAD AQUA: погружение на {d}м...")
        result = platform.start_mission(d)
    elif platform_name == "arctos":
        h = hours if hours else 3.0
        print(f"\n❄️  Запуск миссии NOMAD ARCTOS: патрулирование {h}ч...")
        result = platform.start_mission(h)
    
    print(f"{'✅' if result else '❌'} Миссия {'завершена успешно' if result else 'прервана'}. Статус: {platform.status}")

def execute_rescue(platform_name, token, hq, hsm):
    platform = get_platform(platform_name)
    if not platform: return
    print(f"\n🔐 Инициализация процедуры восстановления для {platform_name.upper()}...")
    result = platform.attempt_rescue(token or "", hq or "", hsm or "")
    print(f"{'✅' if result else '❌'} Восстановление {'успешно' if result else 'отклонено'}. Статус: {platform.status}")

def execute_log(platform_name, level=None):
    platform = get_platform(platform_name)
    if not platform: return
    print(f"\n📜 Журнал платформы {platform_name.upper()}:")
    print("=" * 60)
    entries = platform.witness.get_entries()
    if level:
        entries = [e for e in entries if e['level'] == level.upper()]
    if not entries:
        print("Журнал пуст")
        return
    for entry in entries:
        print(f"[{entry['timestamp']}] [{entry['level']:<8}] [{entry['module']}]")
        print(f"   {entry['message']}")
        print(f"   ↳ SIG: {entry['signature']}\n")

def execute_verify(platform_name):
    platform = get_platform(platform_name)
    if not platform: return
    print(f"\n🔍 Проверка целостности журнала {platform_name.upper()}...")
    is_valid, issues = platform.witness.verify()
    if is_valid:
        print("✅ Журнал целостен. Нарушений не обнаружено.")
    else:
        print(f"❌ Обнаружено нарушений: {len(issues)}")
        for issue in issues:
            print(f"   ⚠️  {issue}")

# --- ИНТЕРАКТИВНАЯ ОБОЛОЧКА (REPL) ---
class KernShell(cmd.Cmd):
    intro = ' Добро пожаловать в KERN OS CLI. Введите help или ? для списка команд.\n'
    prompt = 'kern> '

    def do_status(self, arg):
        """Показать статус платформы. Использование: status <aqua|arctos>"""
        parts = shlex.split(arg)
        if not parts:
            print("Ошибка: укажите платформу (aqua или arctos)")
            return
        execute_status(parts[0])

    def do_mission(self, arg):
        """Запустить миссию. Использование: mission start <platform> [--depth X] [--hours X]"""
        parts = shlex.split(arg)
        if not parts or parts[0] != 'start':
            print("Ошибка: используйте 'mission start <platform> ...'")
            return
        
        platform = parts[1] if len(parts) > 1 else None
        if not platform:
            print("Ошибка: укажите платформу")
            return
            
        # Парсинг аргументов
        depth = hours = None
        for i, p in enumerate(parts):
            if p == '--depth' and i + 1 < len(parts): depth = float(parts[i+1])
            if p == '--hours' and i + 1 < len(parts): hours = float(parts[i+1])
            
        execute_mission(platform, depth, hours)

    def do_rescue(self, arg):
        """Процедура восстановления. Использование: rescue <platform> --token X --hq Y --hsm Z"""
        parts = shlex.split(arg)
        if not parts:
            print("Ошибка: укажите платформу и ключи")
            return
            
        platform = parts[0]
        token = hq = hsm = ""
        for i, p in enumerate(parts):
            if p == '--token' and i + 1 < len(parts): token = parts[i+1]
            if p == '--hq' and i + 1 < len(parts): hq = parts[i+1]
            if p == '--hsm' and i + 1 < len(parts): hsm = parts[i+1]
            
        execute_rescue(platform, token, hq, hsm)

    def do_log(self, arg):
        """Показать журнал. Использование: log <platform> [--level LEVEL]"""
        parts = shlex.split(arg)
        if not parts:
            print("Ошибка: укажите платформу")
            return
            
        platform = parts[0]
        level = None
        for i, p in enumerate(parts):
            if p == '--level' and i + 1 < len(parts): level = parts[i+1]
            
        execute_log(platform, level)

    def do_verify(self, arg):
        """Проверить целостность журнала. Использование: verify <platform>"""
        parts = shlex.split(arg)
        if not parts:
            print("Ошибка: укажите платформу")
            return
        execute_verify(parts[0])

    def do_exit(self, arg):
        """Выйти из оболочки."""
        print("👋 Завершение сеанса KERN OS...")
        return True

    def do_quit(self, arg):
        """Выйти из оболочки."""
        return self.do_exit(arg)

    def default(self, line):
        print(f"Неизвестная команда: {line}. Введите help для списка команд.")

# --- ТОЧКА ВХОДА ---
def main():
    # Если переданы аргументы командной строки — работаем в режиме одной команды
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description="KERN OS CLI")
        subparsers = parser.add_subparsers(dest="command")
        
        # ... (здесь можно оставить старый argparse для one-shot режима, 
        # но для простоты сейчас перенаправим всё в интерактив, если аргументы сложные,
        # или просто запустим shell, если аргументов нет).
        pass # Для краткости в этом примере мы фокусируемся на интерактиве.
        
    # Запуск интерактивной оболочки
    KernShell().cmdloop()

if __name__ == "__main__":
    main()
