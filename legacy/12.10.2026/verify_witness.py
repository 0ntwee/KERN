import hashlib

def verify_witness_log(filename="witness_log.txt"):
    print(f"🔍 Запуск аудита журнала: {filename}\n")
    
    try:
        with open(filename, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print("❌ Файл не найден. Сначала запусти симуляцию.")
        return

    tampered_count = 0
    
    for i, line in enumerate(lines):
        line = line.strip()
        if not line or " | SIG: " not in line:
            continue
            
        # Правильное разделение: берём всё ДО " | SIG: " (без лишнего пробела)
        raw_string = line.split(" | SIG: ")[0]
        saved_sig = line.split(" | SIG: ")[1].strip()
        
        # Пересчитываем хеш от чистой строки
        calculated_sig = hashlib.sha256(raw_string.encode('utf-8')).hexdigest()[:8]
        
        if calculated_sig == saved_sig:
            print(f"✅ Строка {i+1}: Целостность подтверждена.")
        else:
            print(f"⚠️  ВСКРЫТИЕ! Строка {i+1} была изменена!")
            print(f"   Ожидалось: {calculated_sig}")
            print(f"   Найдено:   {saved_sig}")
            tampered_count += 1

    print("\n" + "="*40)
    if tampered_count == 0:
        print("🛡️ АУДИТ ПРОЙДЕН. Журнал не подвергался модификации.")
    else:
        print(f"🚨 КРИТИЧЕСКАЯ УГРОЗА. Обнаружено {tampered_count} фактов вмешательства.")

if __name__ == "__main__":
    verify_witness_log()
