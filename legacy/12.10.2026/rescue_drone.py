import hashlib
from datetime import datetime

# --- КОНФИГУРАЦИЯ ТРЁХ КЛЮЧЕЙ (для эмуляции) ---
# В реальной системе эти данные проверяются аппаратно, а не хранятся в открытом виде
VALID_PHYSICAL_TOKEN = "KEY-ALPHA-774"
VALID_HQ_CODE = "HQ-9921-X"
VALID_HSM_ID = "HSM-AQUA-M1-001"

class Witness:
    """Протокол Свидетель: добавляем записи в существующий лог"""
    def __init__(self, filename="witness_log.txt"):
        self.filename = filename
        
    def log(self, level, module, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        raw_string = f"[{timestamp}] [{level}] [{module}] {message}"
        hash_signature = hashlib.sha256(raw_string.encode('utf-8')).hexdigest()[:8]
        final_entry = f"{raw_string} | SIG: {hash_signature}\n"
        
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(final_entry)
        print(f"📝 [СВИДЕТЕЛЬ] {message}")

class RescueProcedure:
    """Эмуляция процедуры разблокировки по Архитектуре Трёх Ключей"""
    def __init__(self):
        self.witness = Witness()
        print("\n" + "="*50)
        print("🔐 ИНИЦИАЛИЗАЦИЯ ПРОЦЕДУРЫ ВОССТАНОВЛЕНИЯ")
        print("Статус платформы: ФУНКЦИОНАЛЬНЫЙ ОТКАЗ (ЗАБЛОКИРОВАНО)")
        print("="*50 + "\n")

    def request_three_keys(self):
        print("⚠️  ВНИМАНИЕ: Для разблокировки исполнительных механизмов требуется авторизация по Архитектуре Трёх Ключей.")
        
        # Ключ 1: Физический токен
        print("\n[1/3] Вставьте физический токен инженера и введите его ID:")
        token_input = input("> ").strip().upper()
        
        # Ключ 2: Одноразовый код из штаба
        print("\n[2/3] Введите цифровой одноразовый код, полученный из штаба:")
        hq_code_input = input("> ").strip().upper()
        
        # Ключ 3: Биометрия железа (HSM)
        print("\n[3/3] Подключите сервисный кабель. Считывание HSM-ID платформы...")
        print("(Для эмуляции введите ожидаемый HSM-ID платформы)")
        hsm_input = input("> ").strip().upper()
        
        return token_input, hq_code_input, hsm_input

    def execute(self):
        token, hq_code, hsm = self.request_three_keys()
        
        print("\n⏳ Проверка подлинности ключей...")
        
        # Проверка всех трёх условий
        if token == VALID_PHYSICAL_TOKEN and hq_code == VALID_HQ_CODE and hsm == VALID_HSM_ID:
            self.witness.log("INFO", "AUTH", "Авторизация успешна. Совпадение всех 3-х ключей.")
            self.witness.log("ACTION", "PROTOCOL", "СНЯТИЕ БЛОКИРОВКИ: Исполнительные механизмы разблокированы.")
            self.witness.log("ACTION", "PROTOCOL", "ЭНЕРГЕТИКА: Переключение с резервного питания на основное.")
            self.witness.log("MISSION", "STATUS", "Платформа NOMAD AQUA готова к всплытию и дальнейшим указаниям.")
            print("\n✅ ДОСТУП РАЗРЕШЁН. Платформа возвращена в строй.")
        else:
            self.witness.log("CRITICAL", "SECURITY", "ОШИБКА АВТОРИЗАЦИИ: Несовпадение одного или нескольких ключей.")
            self.witness.log("ACTION", "PROTOCOL", "Блокировка сохранена. Увеличение интервала трансляции маяка.")
            self.witness.log("BEACON", "COMMS", "АВАРИЯ. ПОПЫТКА НЕСАНКЦИОНИРОВАННОГО ДОСТУПА. ОЖИДАНИЕ ЭКИПАЖА.")
            print("\n🚨 ДОСТУП ЗАПРЕЩЁН. Платформа остаётся в режиме функционального отказа.")

if __name__ == "__main__":
    procedure = RescueProcedure()
    procedure.execute()
