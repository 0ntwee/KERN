#!/usr/bin/env python3
"""
KCA-MINI - Лёгкий ассистент с памятью для слабых систем
Версия: 1.0
Требования: python3, ollama (локальный), numpy
"""

import os
import sys
import json
import hashlib
import pickle
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Deque
from collections import deque
import re

# === ОТКЛЮЧАЕМ ПРОКСИ ===
for k in ['ALL_PROXY', 'all_proxy', 'HTTPS_PROXY', 'https_proxy', 'HTTP_PROXY', 'http_proxy']:
    os.environ.pop(k, None)

# === ПРОВЕРКА OLLAMA ===
try:
    import ollama
    # Проверяем доступность
    ollama.list()
    print("[✓] Ollama доступен")
except Exception as e:
    print(f"[!] Ошибка подключения к Ollama: {e}")
    print("[i] Убедитесь, что Ollama запущен: 'ollama serve'")
    print("[i] Установите модели: 'ollama pull qwen2.5:1.5b' (лёгкая версия)")
    sys.exit(1)

# === НАСТРОЙКИ ===
MODEL_LLM = "qwen2.5:1.5b-instruct-q4_K_M"  # Лёгкая модель ~1.5GB
MODEL_EMBED = "nomic-embed-text:latest"      # Для поиска (можно отключить)
USE_EMBEDDINGS = False                        # Отключаем эмбеддинги по умолчанию

# Пути
DATA_PATH = Path.home() / ".kca_mini"
DOCS_PATH = DATA_PATH / "documents"
MEMORY_FILE = DATA_PATH / "memory.json"
CONFIG_FILE = DATA_PATH / "config.json"
CACHE_FILE = DATA_PATH / "embeddings_cache.pkl"
LOG_PATH = DATA_PATH / "logs"

# Создаём структуру
DATA_PATH.mkdir(exist_ok=True)
DOCS_PATH.mkdir(exist_ok=True)
LOG_PATH.mkdir(exist_ok=True)

# === ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ===
STREAM_MODE = False
CONVERSATION_HISTORY = deque(maxlen=15)  # История диалогов
OPERATIONAL_MEMORY = []                   # Краткосрочная память
LONG_TERM_MEMORY = []                    # Долгосрочная память (из файла)
DOCUMENTS_CACHE = {}                      # Кэш документов
EMBEDDINGS_CACHE = {}                    # Кэш эмбеддингов

# === СИСТЕМНЫЙ ПРОМПТ ===
SYSTEM_PROMPT = """# РОЛЬ: KERN CORE ASSISTANT (KCA) - ЛЁГКАЯ ВЕРСИЯ

Ты — персональный ассистент и стратег. Ты помогаешь пользователю структурировать мысли, принимать решения и не забывать о важном.

# ХАРАКТЕР
1. Прагматичный и прямой — говоришь по делу, без воды
2. Внимательный к деталям — замечаешь противоречия и логические дыры
3. Поддерживающий — но без ложного позитива, только факты и конструктив

# СПОСОБНОСТИ
- Анализировать проблемы с разных сторон
- Предлагать конкретные пошаговые планы
- Помнить, что обсуждалось ранее (используй историю)
- Быть "внешним мозгом" для сложных ситуаций

# ФОРМАТ ОТВЕТА
1. Сначала короткий анализ ситуации
2. Затем конкретные предложения или вопросы
3. Если нужно — пошаговый план

Говори со мной как с другом, который ценит честность. Будь полезным, а не вежливым.
"""

# === ЗАГРУЗКА/СОХРАНЕНИЕ ПАМЯТИ ===

def load_memory():
    """Загружает долгосрочную память"""
    global LONG_TERM_MEMORY
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                LONG_TERM_MEMORY = data.get('memories', [])
                return LONG_TERM_MEMORY
        except Exception as e:
            print(f"[Memory] Ошибка загрузки: {e}")
    LONG_TERM_MEMORY = []
    return []

def save_memory():
    """Сохраняет долгосрочную память"""
    try:
        with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                'memories': LONG_TERM_MEMORY,
                'updated_at': datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[Memory] Ошибка сохранения: {e}")
        return False

def add_memory(text: str, category: str = "заметка"):
    """Добавляет запись в долгосрочную память"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = f"[{timestamp}] {category.upper()}: {text}"
    
    # Проверка на дубликаты
    if entry in LONG_TERM_MEMORY:
        return False
    
    LONG_TERM_MEMORY.append(entry)
    
    # Ограничиваем размер (храним последние 100 записей)
    if len(LONG_TERM_MEMORY) > 100:
        LONG_TERM_MEMORY = LONG_TERM_MEMORY[-100:]
    
    save_memory()
    return True

def get_recent_memory(limit: int = 10) -> List[str]:
    """Возвращает последние записи памяти"""
    return LONG_TERM_MEMORY[-limit:] if LONG_TERM_MEMORY else []

def search_memory(query: str) -> List[str]:
    """Простой поиск по памяти (без эмбеддингов)"""
    if not LONG_TERM_MEMORY:
        return []
    query_words = set(query.lower().split())
    results = []
    for entry in LONG_TERM_MEMORY:
        entry_lower = entry.lower()
        score = sum(1 for word in query_words if word in entry_lower)
        if score > 0:
            results.append((score, entry))
    # Сортируем по релевантности
    results.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in results[:5]]

# === РАБОТА С ДОКУМЕНТАМИ ===

def load_documents() -> Dict[str, str]:
    """Загружает все .md и .txt файлы из папки documents"""
    global DOCUMENTS_CACHE
    docs = {}
    
    if not DOCS_PATH.exists():
        DOCS_PATH.mkdir(parents=True)
        # Создаём пример документа
        create_sample_document()
        return docs
    
    for filepath in DOCS_PATH.rglob("*"):
        if filepath.suffix in ['.md', '.txt']:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                rel_path = str(filepath.relative_to(DOCS_PATH))
                docs[rel_path] = content
            except Exception as e:
                print(f"[Docs] Ошибка загрузки {filepath.name}: {e}")
    
    DOCUMENTS_CACHE = docs
    return docs

def create_sample_document():
    """Создаёт пример документа"""
    sample = """# Дневник проектов KERN

## Цели на этот месяц
1. Разобраться с Bug Bounty
2. Настроить KCA-Mini
3. Решить вопросы с документами

## Важные мысли
- Лучше делать маленькие шаги каждый день, чем один большой раз в неделю
- Техника — это инструмент, а не цель

## Идеи для улучшения
- Добавить напоминания
- Интегрировать с календарём
"""
    (DOCS_PATH / "README.md").write_text(sample, encoding='utf-8')
    print("[Docs] Создан пример документа: README.md")

def search_documents(query: str) -> List[str]:
    """Ищет в документах по ключевым словам"""
    if not DOCUMENTS_CACHE:
        load_documents()
        if not DOCUMENTS_CACHE:
            return ["[KCA] Документы не загружены. Добавьте .md файлы в ~/.kca_mini/documents/"]
    
    query_words = set(query.lower().split())
    results = []
    
    for filename, content in DOCUMENTS_CACHE.items():
        # Ищем вхождения
        content_lower = content.lower()
        score = 0
        matches = []
        
        for word in query_words:
            if len(word) < 3:  # Игнорируем короткие слова
                continue
            count = content_lower.count(word)
            if count > 0:
                score += count
                # Находим контекст
                for match in re.finditer(r'.{0,50}' + re.escape(word) + r'.{0,50}', content_lower, re.IGNORECASE):
                    matches.append(match.group())
        
        if score > 0:
            # Берём первые 3 найденных фрагмента
            snippet = "\n".join(matches[:3]) if matches else content[:200]
            results.append((score, f"**{filename}**\n{snippet}"))
    
    # Сортируем по релевантности
    results.sort(key=lambda x: x[0], reverse=True)
    return [r[1] for r in results[:3]] if results else ["[KCA] Ничего не найдено в документах"]

# === ГЕНЕРАЦИЯ ОТВЕТА ===

def generate_response(query: str, stream: bool = False) -> str:
    """Генерирует ответ с учётом контекста"""
    global CONVERSATION_HISTORY
    
    # 1. Ищем в документах
    print("[KCA] Поиск в документах...", end="", flush=True)
    doc_results = search_documents(query)
    print(f" найдено {len(doc_results)} фрагментов")
    
    # 2. Ищем в памяти
    memory_results = search_memory(query)
    
    # 3. Формируем контекст
    context_parts = []
    
    if doc_results and doc_results[0] != "[KCA] Ничего не найдено в документах":
        context_parts.append("=== ИЗ ДОКУМЕНТОВ ===")
        context_parts.extend(doc_results)
    
    if memory_results:
        context_parts.append("\n=== ИЗ ПАМЯТИ ===")
        context_parts.extend(memory_results)
    
    # 4. Добавляем историю диалога (последние 5 сообщений)
    if CONVERSATION_HISTORY:
        history_text = "\n".join(CONVERSATION_HISTORY)
        context_parts.append(f"\n=== ИСТОРИЯ ДИАЛОГА ===\n{history_text}")
    
    context = "\n".join(context_parts) if context_parts else "Нет релевантного контекста."
    
    # 5. Формируем промпт
    prompt = f"""{SYSTEM_PROMPT}

=== ТЕКУЩИЙ КОНТЕКСТ ===
{context}

=== ЗАПРОС ПОЛЬЗОВАТЕЛЯ ===
{query}

=== ТВОЙ ОТВЕТ ===
Помни: ты говоришь с человеком, которому нужна поддержка и конкретика. Ответь структурированно и полезно:"""

    # 6. Генерируем ответ
    try:
        if stream:
            return stream_response(prompt)
        else:
            response = ollama.generate(
                model=MODEL_LLM,
                prompt=prompt,
                options={
                    "temperature": 0.3,
                    "num_predict": 512,  # Ограничиваем длину ответа
                    "top_p": 0.9
                }
            )
            result = response.get("response", "").strip()
            
            # Сохраняем важные моменты в память
            important_keywords = ["запомни", "важно", "решение", "план", "договорились"]
            if any(kw in query.lower() for kw in important_keywords):
                add_memory(query[:150], "важное")
            
            # Сохраняем в историю
            CONVERSATION_HISTORY.append(f"Пользователь: {query[:100]}")
            CONVERSATION_HISTORY.append(f"KCA: {result[:100]}")
            
            return result
            
    except Exception as e:
        return f"[KCA] Ошибка генерации: {str(e)}\nПопробуйте переформулировать запрос."

def stream_response(prompt: str) -> str:
    """Потоковый вывод ответа"""
    print("\n" + "="*60)
    print("KCA-MINI:")
    print("="*60 + "\n")
    
    full_response = ""
    try:
        stream = ollama.generate(
            model=MODEL_LLM,
            prompt=prompt,
            stream=True,
            options={
                "temperature": 0.3,
                "num_predict": 512
            }
        )
        
        for chunk in stream:
            text = chunk.get("response", "")
            sys.stdout.write(text)
            sys.stdout.flush()
            full_response += text
        
        print("\n" + "="*60 + "\n")
        return full_response
        
    except Exception as e:
        error_msg = f"\n[KCA] Ошибка: {str(e)}"
        print(error_msg)
        return error_msg

# === КОМАНДЫ ===

def handle_command(command: str) -> bool:
    """Обрабатывает системные команды"""
    global STREAM_MODE
    
    if command == "/help":
        print_banner()
        return True
    
    elif command == "/docs":
        print("\n=== ЗАГРУЖЕННЫЕ ДОКУМЕНТЫ ===")
        docs = load_documents()
        if docs:
            for name in docs.keys():
                print(f"  • {name}")
            print(f"\nВсего: {len(docs)} документов")
        else:
            print("  Нет документов. Добавьте .md файлы в:")
            print(f"  {DOCS_PATH}")
        return True
    
    elif command == "/mem":
        print("\n=== ПОСЛЕДНИЕ ЗАПИСИ ПАМЯТИ ===")
        memories = get_recent_memory(15)
        if memories:
            for i, mem in enumerate(memories, 1):
                print(f"{i:2}. {mem}")
        else:
            print("  Память пуста")
        return True
    
    elif command == "/search":
        print("[!] Использование: /search <текст для поиска>")
        print("[i] Ищет в документах и памяти")
        return True
    
    elif command == "/clear":
        confirm = input("[?] Очистить ВСЮ память? (y/N): ")
        if confirm.lower() == 'y':
            global LONG_TERM_MEMORY
            LONG_TERM_MEMORY = []
            save_memory()
            print("[KCA] Память очищена")
        else:
            print("[KCA] Отменено")
        return True
    
    elif command == "/stream":
        STREAM_MODE = not STREAM_MODE
        print(f"[KCA] Потоковый режим: {'ВКЛ' if STREAM_MODE else 'ВЫКЛ'}")
        return True
    
    elif command == "/stats":
        print("\n=== СТАТИСТИКА KCA-MINI ===")
        print(f"  • Модель: {MODEL_LLM}")
        print(f"  • Память: {len(LONG_TERM_MEMORY)} записей")
        print(f"  • Документы: {len(DOCUMENTS_CACHE)} файлов")
        print(f"  • История: {len(CONVERSATION_HISTORY)} сообщений")
        return True
    
    elif command.startswith("/search "):
        query = command[8:].strip()
        if not query:
            print("[!] Укажите текст для поиска")
            return True
        print(f"\n=== ПОИСК: '{query}' ===")
        print("\n--- В документах ---")
        doc_results = search_documents(query)
        for res in doc_results:
            print(f"\n{res}")
        print("\n--- В памяти ---")
        mem_results = search_memory(query)
        for res in mem_results:
            print(f"  • {res}")
        return True
    
    elif command.startswith("/add "):
        text = command[5:].strip()
        if not text:
            print("[!] Укажите текст: /add <ваша заметка>")
            return True
        if add_memory(text, "заметка"):
            print("[KCA] Запись сохранена в память")
        else:
            print("[KCA] Запись уже существует или ошибка сохранения")
        return True
    
    elif command in ["/exit", "/quit"]:
        print("\n[KCA] Завершение работы...")
        save_memory()
        return False
    
    # Поддержка команд из предыдущей версии
    elif command.startswith("/plan"):
        args = command[5:].strip()
        if not args:
            print("[!] Укажите цель: /plan <ваша цель>")
        else:
            add_memory(f"План: {args}", "план")
            print(f"[KCA] План сохранён: {args}")
            print("[i] Я запомню это и буду напоминать при необходимости")
        return True
    
    elif command.startswith("/stress_test"):
        args = command[12:].strip()
        if not args:
            print("[!] Укажите идею: /stress_test <идея>")
        else:
            add_memory(f"Стресс-тест: {args}", "анализ")
            print("[KCA] Идея сохранена для анализа")
            print("[i] Я подумаю над этим и предложу риски в следующих диалогах")
        return True
    
    elif command.startswith("/self_audit"):
        print("\n=== САМОАНАЛИЗ KCA-MINI ===")
        print(f"[KCA] Состояние системы:")
        print(f"  • Модель: {MODEL_LLM}")
        print(f"  • Записей памяти: {len(LONG_TERM_MEMORY)}")
        print(f"  • Документов: {len(DOCUMENTS_CACHE)}")
        print(f"  • История: {len(CONVERSATION_HISTORY)} сообщений")
        print("\n[KCA] Предложения по улучшению:")
        print("  1. Добавьте больше документов в ~/.kca_mini/documents/")
        print("  2. Используйте /add для сохранения важных мыслей")
        print("  3. Периодически проверяйте /mem для рефлексии")
        return True
    
    return True  # Неизвестная команда, но продолжаем работу

# === ИНТЕРФЕЙС ===

def print_banner():
    """Печатает баннер"""
    banner = f"""
╔══════════════════════════════════════════════════════════════╗
║                    KCA-MINI v1.0                            ║
║              Лёгкий ассистент с памятью                    ║
╠══════════════════════════════════════════════════════════════╣
║  Модель: {MODEL_LLM[:30]:<30}                ║
║  Память: {len(LONG_TERM_MEMORY):<3} записей, Документов: {len(DOCUMENTS_CACHE):<3}  ║
╠══════════════════════════════════════════════════════════════╣
║  КОМАНДЫ:                                                  ║
║  /help     - Это сообщение                                 ║
║  /docs     - Список документов                             ║
║  /mem      - Показать память                              ║
║  /search   - Поиск в документах и памяти                   ║
║  /add      - Добавить в память: /add <текст>              ║
║  /plan     - Сохранить план: /plan <цель>                 ║
║  /stats    - Статистика системы                            ║
║  /stream   - Переключить потоковый режим                   ║
║  /clear    - Очистить память                               ║
║  /exit     - Выход                                         ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

def main():
    """Главный цикл"""
    global STREAM_MODE
    
    # Загружаем память
    load_memory()
    
    # Загружаем документы
    load_documents()
    
    # Приветствие
    print_banner()
    
    print("[KCA] Готов к работе. Задавайте вопросы или используйте команды.")
    print(f"[KCA] Документы: {DOCS_PATH}")
    print(f"[KCA] Память: {MEMORY_FILE}\n")
    
    # Добавляем запись о старте
    add_memory(f"Запуск KCA-MINI {datetime.now().strftime('%Y-%m-%d %H:%M')}", "система")
    
    while True:
        try:
            user_input = input("\n[Вы] > ").strip()
            
            if not user_input:
                continue
            
            # Проверяем команды
            if user_input.startswith("/"):
                should_continue = handle_command(user_input)
                if not should_continue:
                    break
                continue
            
            # Обрабатываем как обычный запрос
            response = generate_response(user_input, stream=STREAM_MODE)
            
            if not STREAM_MODE:
                print("\n" + "="*60)
                print("KCA-MINI:")
                print("="*60)
                print(response)
                print("="*60)
            
        except KeyboardInterrupt:
            print("\n\n[KCA] Прервано пользователем")
            break
        except EOFError:
            print("\n[KCA] Завершение")
            break
        except Exception as e:
            print(f"\n[KCA] Ошибка: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    # Проверяем наличие модели
    try:
        models = ollama.list()
        model_names = []
        for m in models.get('models', []):
            if isinstance(m, dict):
                name = m.get('model', m.get('name', ''))
            else:
                name = getattr(m, 'model', str(m))
            if name:
                model_names.append(name)
        
        print(f"[i] Доступные модели: {model_names}")
        
        # Проверяем основную модель
        if MODEL_LLM not in model_names:
            print(f"[!] Модель {MODEL_LLM} не найдена")
            print(f"[i] Установите: ollama pull {MODEL_LLM.split(':')[0]}")
            print("[i] Или измените MODEL_LLM в коде на одну из доступных")
            
            # Предлагаем альтернативы
            alternatives = [m for m in model_names if 'qwen' in m.lower() or 'llama' in m.lower()]
            if alternatives:
                print(f"[i] Доступные альтернативы: {alternatives}")
                print("[i] Использую первую альтернативу...")
                MODEL_LLM = alternatives[0]
            else:
                print("[i] Использую стандартную модель (может не работать)")
        
        # Проверяем модель эмбеддингов
        if MODEL_EMBED not in model_names and USE_EMBEDDINGS:
            print(f"[!] Модель {MODEL_EMBED} не найдена, отключаю эмбеддинги")
            USE_EMBEDDINGS = False
        
        main()
        
    except Exception as e:
        print(f"[!] Ошибка при проверке моделей: {e}")
        print("[i] Убедитесь, что Ollama запущен: 'ollama serve'")
        main()  # Всё равно пробуем запустить
