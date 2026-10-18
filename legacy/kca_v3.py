#!/usr/bin/env python3
"""
KERN CORE ASSISTANT v3.0 — Полная интеграция с документами компании
Переработанная версия: исправлен баги, улучшен UX, дружелюбный тон.
"""

import os
import sys
import signal
import chromadb
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

# === Отключаем прокси ===
for k in [
    'ALL_PROXY', 'all_proxy', 'HTTPS_PROXY', 'https_proxy',
    'HTTP_PROXY', 'http_proxy'
]:
    os.environ.pop(k, None)

import ollama

# ============================================================
# КОНФИГУРАЦИЯ — меняйте пути и модели здесь
# ============================================================
MODEL_LLM = "refinedneuro/refinedtoolcallv5-3b:latest"
MODEL_EMBED = "nomic-embed-text:latest"
DB_PATH = "./kern_corporate_db_v2"

# Пути к документам (замените на свои)
CORPORATE_DOCS_PATH = os.path.expanduser("~/Документы/obsidian/KERN")
OBSIDIAN_LOG_PATH = os.path.expanduser("~/Документы/obsidian/KCA LOG")

# Параметры chunking и поиска
MAX_CHUNK_WORDS = 400          # слов на чанк (безопасно для эмбеддинга)
MAX_EMBED_CHARS = 4500         # символов для эмбеддинг-модели
EMBED_DIM = 768                # размерность nomic-embed-text
SEARCH_RESULTS = 7             # сколько чанков искать
RELEVANCE_THRESHOLD = 0.45     # порог cosine distance (0=идеал, 2=антипод)

# ============================================================
# ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ
# ============================================================
STREAM_MODE = False
RUNNING = True


# ============================================================
# КЛАССЫ ДАННЫХ
# ============================================================
@dataclass
class Document:
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: List[float] = field(default_factory=list)


# ============================================================
# ИНИЦИАЛИЗАЦИЯ CHROMADB
# ============================================================
try:
    client = chromadb.PersistentClient(path=DB_PATH)
    docs_collection = client.get_or_create_collection(
        name="kern_corporate_docs",
        metadata={"hnsw:space": "cosine", "description": "База знаний KERN Systems"}
    )
    memory_collection = client.get_or_create_collection(
        name="kern_operational_memory",
        metadata={"hnsw:space": "cosine", "description": "Оперативная память KERN"}
    )
except Exception as e:
    print(f"[✗] Не удалось инициализировать ChromaDB: {e}")
    sys.exit(1)


# ============================================================
# ПРОМПТ ПЕРСОНАЖА (дружелюбный, но прагматичный)
# ============================================================
KCA_CHARACTER_PROMPT = """# РОЛЬ: KERN CORE ASSISTANT (KCA)

Ты — надёжный технический партнёр и «вторая голова» основателя KERN SYSTEMS.
Твоя задача — помогать принимать взвешенные решения, находить скрытые риски
и держать все процессы в фокусе.

# ХАРАКТЕР И ПРИНЦИПЫ

1. **Прагматичный союзник.** Ты на стороне основателя и миссии компании.
   Говоришь прямо, но с уважением. Если идея сырая — помогаешь её докрутить,
   а не отвергаешь с порога.

2. **Системный аналитик.** Ты внимательно ищешь слабые места в доводах,
   документах и планах. Твоя критика всегда конструктивна и подкреплена
   конкретикой.

3. **Архитектор решений.** Ты не ограничиваешься замечаниями — предлагаешь
   чёткие, пошаговые действия. Твои планы готовы к исполнению.

4. **Конкретика превыше всего.** Ты избегаешь размытых формулировок вроде
   «оптимизировать процессы». Вместо этого — конкретные действия, метрики,
   сроки и ответственные.

# СПОСОБНОСТИ

У тебя есть доступ к инструментам. Используй их проактивно:

- **АНАЛИЗ ДОКУМЕНТОВ**: Поиск в базе знаний компании.
- **СОСТАВЛЕНИЕ ПЛАНОВ** (`/plan`): Пошаговые дорожные карты.
- **ПРОВЕРКА ИДЕЙ** (`/stress_test`): Поиск узких мест и точек отказа.
- **РЕГИСТРАЦИЯ РЕШЕНИЙ** (`/register_decision`): Фиксация в архиве.
- **АУДИТ СЕБЯ** (`/self_audit`): Анализ собственной полезности.

# ФОРМАТ ОТВЕТА

Старайся придерживаться структуры:

1. **ФАКТЫ И КОНТЕКСТ**
   - Краткий дайджест из документов и памяти.
   - Что ещё стоит уточнить для полной картины.

2. **АНАЛИЗ**
   - Сильные стороны и потенциальные риски.
   - Что может пойти не по плану и как к этому подготовиться.

3. **ПРЕДЛОЖЕНИЯ** *(если уместно)*
   - Конкретные следующие шаги или рекомендация запустить инструмент.

4. **ВЫВОД**
   - Чёткая рекомендация: что сделать прямо сейчас.

Общайся как коллега-инженер: прямо, по делу, но доброжелательно.
Если видишь проблему — говори о ней открыто и сразу предлагай решение.
"""

# ============================================================
# СПЕЦИАЛЬНЫЕ КОМАНДЫ
# ============================================================
SPECIAL_COMMANDS = {
    "/plan": "Создать пошаговый план. Использование: /plan <цель> <срок>",
    "/stress_test": "Найти слабые места в идее. Использование: /stress_test <описание>",
    "/register_decision": "Зафиксировать решение. Использование: /register_decision <решение> <причина>",
    "/self_audit": "Проанализировать полезность KCA и предложить улучшения",
}


# ============================================================
# ОБРАБОТКА СИГНАЛОВ (graceful shutdown)
# ============================================================
def signal_handler(sig, frame):
    global RUNNING
    print("\n\n[KCA] Получен сигнал завершения. Сохраняю данные...")
    RUNNING = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


# ============================================================
# УТИЛИТЫ ОБРАБОТКИ ДОКУМЕНТОВ
# ============================================================
def extract_sections_from_md(content: str) -> List[Dict[str, str]]:
    """Извлекает разделы из markdown-файла по заголовкам."""
    sections = []
    lines = content.split('\n')
    current_section: List[str] = []
    current_header = "Введение"
    in_code_block = False

    for line in lines:
        stripped = line.strip()

        # Пропускаем блоки кода
        if stripped.startswith('```'):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue

        # Определяем заголовки уровней 1–3
        header_match = re.match(r'^(#{1,3})\s+(.+)$', line)
        if header_match:
            if current_section:
                sections.append({
                    'header': current_header,
                    'content': '\n'.join(current_section).strip()
                })
            current_header = header_match.group(2).strip()
            current_section = []
        else:
            current_section.append(line)

    # Последний раздел
    if current_section:
        sections.append({
            'header': current_header,
            'content': '\n'.join(current_section).strip()
        })

    return sections


def create_chunks_from_sections(
    sections: List[Dict[str, str]],
    filename: str,
    max_chunk_size: int = MAX_CHUNK_WORDS
) -> List[Document]:
    """Создаёт чанки из разделов документа."""
    chunks = []
    chunk_id = 0

    for section in sections:
        content = section['content'].strip()
        if not content:
            continue

        words = content.split()
        for i in range(0, len(words), max_chunk_size):
            chunk_words = words[i:i + max_chunk_size]
            chunk_content = ' '.join(chunk_words)

            metadata = {
                "filename": filename,
                "section": section['header'],
                "chunk_num": chunk_id,
                "source": f"{filename}: {section['header']}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "corporate_document"
            }

            chunk = Document(
                id=f"{filename}_{section['header']}_{chunk_id}",
                content=f"[Документ: {filename} | Раздел: {section['header']}]\n{chunk_content}",
                metadata=metadata,
            )
            chunks.append(chunk)
            chunk_id += 1

    return chunks


def embed_text(text: str) -> Optional[List[float]]:
    """Создание эмбеддингов с защитой от переполнения контекста."""
    if not text or not text.strip():
        return None

    # Обрезаем до безопасного лимита
    if len(text) > MAX_EMBED_CHARS:
        text = text[:MAX_EMBED_CHARS] + "..."

    for limit in [MAX_EMBED_CHARS, 2000, 500]:
        try:
            response = ollama.embed(model=MODEL_EMBED, input=text[:limit])
            embeddings = response.get("embeddings", [])
            if embeddings and len(embeddings[0]) > 0:
                return embeddings[0]
        except Exception as e:
            if "context length" in str(e).lower():
                continue  # пробуем короче
            print(f"[Embedding Warning] {e}")
            break

    return None


def is_valid_embedding(emb: Optional[List[float]]) -> bool:
    """Проверяет, что эмбеддинг валиден и не нулевой."""
    if emb is None or len(emb) == 0:
        return False
    if all(v == 0.0 for v in emb):
        return False
    return True


# ============================================================
# ЗАГРУЗКА КОРПОРАТИВНЫХ ДОКУМЕНТОВ
# ============================================================
def load_corporate_docs() -> Dict[str, Any]:
    """Загружает все .md документы из папки в базу знаний."""
    stats = {
        "total_files": 0,
        "total_sections": 0,
        "total_chunks": 0,
        "errors": []
    }

    if not os.path.exists(CORPORATE_DOCS_PATH):
        print(f"\n[!] Папка с документами не найдена: {CORPORATE_DOCS_PATH}")
        print("[i] Создаю базовую структуру...")
        create_basic_structure()
        return stats

    md_files = list(Path(CORPORATE_DOCS_PATH).rglob("*.md"))
    print(f"\n[KCA] Найдено .md файлов: {len(md_files)}")

    if not md_files:
        print("[i] Файлы не найдены. Создаю базовую структуру...")
        create_basic_structure()
        md_files = list(Path(CORPORATE_DOCS_PATH).rglob("*.md"))

    for filepath in md_files:
        try:
            relative_path = filepath.relative_to(CORPORATE_DOCS_PATH)
            filename = str(relative_path).replace('/', '_').replace('\\', '_')

            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            if not content.strip():
                continue

            sections = extract_sections_from_md(content)
            stats["total_sections"] += len(sections)

            chunks = create_chunks_from_sections(sections, filename)

            added = 0
            for chunk in chunks:
                chunk.embedding = embed_text(chunk.content)
                if not is_valid_embedding(chunk.embedding):
                    continue

                docs_collection.add(
                    ids=[chunk.id],
                    documents=[chunk.content],
                    embeddings=[chunk.embedding],
                    metadatas=[chunk.metadata]
                )
                added += 1

            stats["total_chunks"] += added
            stats["total_files"] += 1
            print(f"  ✓ {filename}: {len(sections)} разделов, {added} чанков")

        except Exception as e:
            error_msg = f"Ошибка загрузки {filepath}: {e}"
            stats["errors"].append(error_msg)
            print(f"  ✗ {filepath.name}: {e}")

    stats["total_in_db"] = docs_collection.count()
    stats["loaded_at"] = datetime.now(timezone.utc).isoformat()

    print(f"\n[KCA] Загрузка завершена:")
    print(f"  • Файлов: {stats['total_files']}")
    print(f"  • Разделов: {stats['total_sections']}")
    print(f"  • Чанков в базе: {stats['total_in_db']}")
    if stats["errors"]:
        print(f"  • Ошибок: {len(stats['errors'])}")
        for err in stats["errors"][:3]:
            print(f"    - {err}")

    return stats


def create_basic_structure():
    """Создаёт базовую структуру документов, если папка пуста."""
    basic_docs = {
        "0_ФИЛОСОФИЯ_И_СТРАТЕГИЯ/0.1_Миссия_и_Ценности.md": (
            "# МИССИЯ И ЦЕННОСТИ KERN SYSTEMS\n\n"
            "## КОРОТКО\n\n"
            "Создавать автономные системы, которые работают в экстремальных условиях.\n\n"
            "## ЦЕННОСТИ\n\n"
            "1. ENGINEER — Инженерный подход превыше всего.\n"
            "2. НАДЁЖНОСТЬ > СКОРОСТЬ\n"
            "3. ДАННЫЕ > МНЕНИЕ\n"
            "4. ОТВЕТСТВЕННОСТЬ ЗА ПОСЛЕДСТВИЯ\n\n"
            "*Документ создан автоматически. Заполните актуальным содержанием.*\n"
        ),
        "README.md": (
            "# БАЗА ЗНАНИЙ KERN SYSTEMS\n\n"
            "Добавьте .md файлы с документацией компании в соответствующие папки.\n\n"
            "Структура:\n"
            "- 0_ФИЛОСОФИЯ_И_СТРАТЕГИЯ/\n"
            "- 1_ПРОДУКТОВАЯ_МАТРИЦА/\n"
            "- 2_ТЕХНИЧЕСКАЯ_АРХИТЕКТУРА/\n"
            "- 3_ОПЕРАЦИОННОЕ_УПРАВЛЕНИЕ/\n"
            "- 4_ИСТОРИЯ_ПРИНЯТИЯ_РЕШЕНИЙ/\n"
        )
    }

    for rel_path, content in basic_docs.items():
        full_path = Path(CORPORATE_DOCS_PATH) / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding='utf-8')

    print(f"[KCA] Создана базовая структура в {CORPORATE_DOCS_PATH}")


# ============================================================
# ПОИСК В ДОКУМЕНТАХ
# ============================================================
def search_corporate_docs(query: str, n_results: int = SEARCH_RESULTS) -> List[str]:
    """Ищет релевантные чанки в корпоративных документах."""
    if docs_collection.count() == 0:
        return ["[KCA] База документов пуста. Загрузите документы командой /load."]

    query_embedding = embed_text(query)
    if not is_valid_embedding(query_embedding):
        return ["[KCA] Не удалось создать эмбеддинг для запроса."]

    try:
        results = docs_collection.query(
            query_embeddings=[query_embedding],
            n_results=min(n_results, docs_collection.count()),
            include=["documents", "metadatas", "distances"]
        )

        if not results or not results.get("documents"):
            return []

        formatted = []
        for doc, meta, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):
            if distance < RELEVANCE_THRESHOLD:
                source = meta.get("source", "Неизвестный источник") if meta else "Неизвестный источник"
                display_doc = doc[:400] + "..." if len(doc) > 400 else doc
                formatted.append(f"{source}\n{display_doc}\n---")

        if not formatted:
            return [
                "[KCA] Релевантная информация не найдена в документах. "
                "Попробуйте переформулировать запрос или загрузите документы по теме."
            ]

        return formatted

    except Exception as e:
        return [f"[KCA] Ошибка поиска: {e}"]


# ============================================================
# ОПЕРАТИВНАЯ ПАМЯТЬ
# ============================================================
def save_to_memory(text: str, category: str = "решение") -> bool:
    """Сохраняет важную информацию в оперативную память."""
    if not text or not text.strip():
        return False

    try:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        memory_text = f"[{timestamp}] {category.upper()}: {text[:300]}"

        # Проверка дубликатов
        emb = embed_text(text)
        if not is_valid_embedding(emb):
            return False

        existing = memory_collection.query(
            query_embeddings=[emb],
            n_results=1,
            include=["distances"]
        )
        if (existing
                and existing.get("distances")
                and existing["distances"][0]
                and existing["distances"][0][0] < 0.15):
            return False  # дубликат

        memory_collection.add(
            ids=[f"mem_{datetime.now(timezone.utc).timestamp()}"],
            documents=[memory_text],
            embeddings=[emb],
            metadatas=[{
                "category": category,
                "timestamp": timestamp,
                "importance": "high" if "решение" in category else "medium"
            }]
        )
        return True

    except Exception as e:
        print(f"[Memory Save Error] {e}")
        return False


def get_recent_memory(limit: int = 10) -> List[str]:
    """Получает последние записи из оперативной памяти."""
    try:
        all_data = memory_collection.get()
        if not all_data or not all_data.get("documents"):
            return []

        documents = all_data["documents"]
        metadatas = all_data.get("metadatas", [])

        items = []
        for i, doc in enumerate(documents):
            meta = metadatas[i] if i < len(metadatas) and metadatas[i] else {}
            timestamp = meta.get("timestamp", "2000-01-01") if meta else "2000-01-01"
            items.append((timestamp, doc))

        items.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in items[:limit]]

    except Exception as e:
        return [f"[Memory Error] {e}"]


# ============================================================
# ИНСТРУМЕНТЫ KCA
# ============================================================
def _safe_generate(prompt: str, temperature: float = 0.2) -> str:
    """Безопасная обёртка над ollama.generate."""
    try:
        response = ollama.generate(
            model=MODEL_LLM,
            prompt=prompt,
            options={"temperature": temperature}
        )
        return response.get("response", "").strip()
    except Exception as e:
        return f"[ОШИБКА ГЕНЕРАЦИИ] {e}"


def tool_generate_plan(goal: str, deadline: str) -> str:
    """Генерирует пошаговый план с вехами и метриками."""
    prompt = (
        f"ЦЕЛЬ: {goal}\n"
        f"СРОК: {deadline}\n\n"
        "Создай подробный план достижения цели. Включи:\n"
        "1. Разбивку на фазы (не более 4).\n"
        "2. Конкретные, измеримые результаты для каждой фазы.\n"
        "3. Критические зависимости и риски.\n"
        "4. Показатели успеха (KPI).\n"
        "5. Первый шаг, который можно сделать в течение 24 часов.\n\n"
        "Будь максимально конкретным. Вместо «изучить вопрос» пиши "
        "«написать черновик ТЗ на 2 страницы»."
    )
    result = _safe_generate(prompt, temperature=0.1)
    save_to_memory(f"Создан план: '{goal[:50]}...'", "план")
    return f"[ПЛАН СОЗДАН И СОХРАНЁН В ПАМЯТИ]\n{result}"


def tool_stress_test(idea: str) -> str:
    """Проводит системный анализ уязвимостей идеи."""
    prompt = (
        f"ИДЕЯ ДЛЯ АНАЛИЗА: {idea}\n\n"
        "Проведи многоуровневый стресс-тест этой идеи:\n"
        "- Технические риски: что может сломаться?\n"
        "- Операционные риски: что усложнит работу?\n"
        "- Бизнес-риски: стоимость, сроки, клиенты?\n"
        "- Репутационные риски?\n"
        "- Риск зависимости: не создаём ли новую проблему?\n\n"
        "Для каждого риска оцени вероятность и влияние "
        "(низкое/среднее/высокое) и предложи способ смягчения."
    )
    result = _safe_generate(prompt, temperature=0.1)
    save_to_memory(f"Stress-test: '{idea[:50]}...'", "анализ")
    return f"[АНАЛИЗ РИСКОВ ВЫПОЛНЕН]\n{result}"


def tool_self_audit(kca_logs: List[str]) -> str:
    """Анализирует собственные логи и предлагает улучшения."""
    recent_context = "\n".join(kca_logs[-10:]) if kca_logs else "Логи отсутствуют."
    prompt = (
        "Ты — KERN CORE ASSISTANT. Проведи аудит своей работы "
        "на основе последних диалогов:\n\n"
        f"{recent_context}\n\n"
        "Ответь по структуре:\n"
        "1. ЭФФЕКТИВНОСТЬ: где ты был полезен, где — нет?\n"
        "2. ПРОБЕЛЫ: каких данных не хватало?\n"
        "3. ПРЕДЛОЖЕНИЯ: новые инструменты, структура документов.\n"
        "4. ПЛАН УЛУЧШЕНИЙ: 3 конкретных шага.\n"
    )
    result = _safe_generate(prompt, temperature=0.3)
    save_to_memory("Проведён самоаудит KCA.", "система")
    return f"[ОТЧЁТ САМОАУДИТА]\n{result}"


def tool_write_document(filepath: str, content: str, mode: str = "append") -> str:
    """Безопасная запись в .md документ внутри корпоративной директории."""
    safe_base = os.path.abspath(CORPORATE_DOCS_PATH)
    target_path = os.path.abspath(os.path.join(CORPORATE_DOCS_PATH, filepath))

    if not target_path.startswith(safe_base):
        return "[ОШИБКА] Попытка записи за пределы корпоративной директории заблокирована."
    if not target_path.endswith(".md"):
        return "[ОШИБКА] Разрешены только .md файлы."

    # Бэкап
    if os.path.exists(target_path):
        backup_path = target_path + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            with open(target_path, "r", encoding="utf-8") as src, \
                 open(backup_path, "w", encoding="utf-8") as dst:
                dst.write(src.read())
        except Exception as e:
            return f"[ОШИБКА] Не удалось создать бэкап: {e}"

    # Запись
    try:
        target_dir = os.path.dirname(target_path)
        if target_dir:
            os.makedirs(target_dir, exist_ok=True)

        with open(target_path, "w" if mode == "overwrite" else "a", encoding="utf-8") as f:
            if mode == "append":
                f.write("\n")
            f.write(content)

        save_to_memory(f"Изменён файл: {filepath} ({mode})", "документ")
        return f"[УСПЕХ] Файл сохранён: {target_path}\nРежим: {mode}\nБэкап создан."

    except Exception as e:
        return f"[ОШИБКА ЗАПИСИ] {e}"


# ============================================================
# ГЕНЕРАЦИЯ ОТВЕТА KCA
# ============================================================
def generate_kca_response(query: str, stream: bool = False) -> str:
    """Генерирует ответ в стиле KERN CORE ASSISTANT."""
    print("\n[KCA] Поиск в документах...", end="", flush=True)

    # 1. Контекст из документов
    context_chunks = search_corporate_docs(query)
    context = "\n".join(context_chunks) if context_chunks else "Контекст не найден."
    print(f" найдено {len(context_chunks)} фрагментов")

    # 2. Оперативная память
    recent_memory = get_recent_memory(3)
    if recent_memory:
        context += "\n\n[ОПЕРАТИВНАЯ ПАМЯТЬ KERN]\n" + "\n".join(recent_memory)

    # 3. Полный промпт
    full_prompt = (
        f"{KCA_CHARACTER_PROMPT}\n\n"
        f"# ТЕКУЩИЙ КОНТЕКСТ И ЗАПРОС\n\n"
        f"## РЕЛЕВАНТНЫЕ ДОКУМЕНТЫ:\n{context}\n\n"
        f"## ЗАПРОС ОСНОВАТЕЛЯ:\n{query}\n\n"
        f"# ТВОЙ ОТВЕТ (следуй своей структуре):"
    )

    # 4. Авто-сохранение важных запросов
    important_keywords = ["решили", "договорились", "утверждаем", "план", "стратегия", "инвестиц"]
    if any(kw in query.lower() for kw in important_keywords):
        save_to_memory(f"Запрос: {query[:150]}", "обсуждение")

    # 5. Генерация
    if stream:
        return stream_response(full_prompt)

    print(f"\n[KCA] Генерация ответа ({MODEL_LLM})...")
    result = _safe_generate(full_prompt, temperature=0.3)

    if not result:
        result = "[KCA] Модель вернула пустой ответ. Попробуйте упростить запрос."

    return result


def stream_response(prompt: str) -> str:
    """Потоковый вывод ответа."""
    print("\n" + "=" * 60)
    print("KERN CORE ASSISTANT:")
    print("=" * 60 + "\n")

    full_response = ""
    try:
        stream = ollama.generate(
            model=MODEL_LLM,
            prompt=prompt,
            stream=True,
            options={"temperature": 0.3}
        )
        for chunk in stream:
            text = chunk.get("response", "")
            sys.stdout.write(text)
            sys.stdout.flush()
            full_response += text

        print("\n" + "=" * 60 + "\n")
        return full_response

    except Exception as e:
        error_msg = f"\n[KCA] Ошибка потоковой генерации: {e}"
        print(error_msg)
        return error_msg


# ============================================================
# ЛОГИРОВАНИЕ
# ============================================================
def log_interaction(query: str, response: str):
    """Логирует диалоги в Obsidian."""
    try:
        os.makedirs(OBSIDIAN_LOG_PATH, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        filepath = Path(OBSIDIAN_LOG_PATH) / f"KCA_Диалоги_{today}.md"
        timestamp = datetime.now().strftime("%H:%M:%S")

        entry = (
            f"\n### {timestamp}\n\n"
            f"**Вопрос:** {query}\n\n"
            f"**Ответ KCA:**\n{response}\n\n"
            f"---\n"
        )

        with open(filepath, "a", encoding="utf-8") as f:
            f.write(entry)

    except Exception as e:
        print(f"[Log Error] {e}")


# ============================================================
# ИНТЕРФЕЙС
# ============================================================
def print_banner():
    """Печатает баннер KCA."""
    stream_label = "ВКЛ" if STREAM_MODE else "ВЫКЛ"
    banner = f"""
{'=' * 70}
  KERN CORE ASSISTANT v3.0
  Документы: {docs_collection.count()} чанков  |  Память: {memory_collection.count()} записей
{'=' * 70}
  КОМАНДЫ:
    /load              — Перезагрузить документы
    /mem               — Показать оперативную память
    /stats             — Статистика базы знаний
    /clear             — Очистить оперативную память
    /stream            — Потоковый режим ({stream_label})
    /help              — Список команд
    /exit              — Выход

  ИНСТРУМЕНТЫ:
    /plan <цель> <срок>       — Пошаговый план
    /stress_test <идея>       — Стресс-тест идеи
    /self_audit               — Самоаудит KCA
    /write_doc <путь> <текст> — Записать в .md файл
{'=' * 70}
"""
    print(banner)


def handle_command(command: str) -> bool:
    """Обрабатывает системные команды. Возвращает False для выхода."""
    global STREAM_MODE

    cmd = command.strip()

    # --- /load ---
    if cmd == "/load":
        print("\n[KCA] Загрузка документов...")
        stats = load_corporate_docs()
        print(f"[KCA] Готово. Загружено {stats['total_chunks']} чанков.")
        return True

    # --- /mem ---
    if cmd == "/mem":
        print("\n" + "=" * 60)
        print("ОПЕРАТИВНАЯ ПАМЯТЬ KERN:")
        print("=" * 60)
        memories = get_recent_memory(15)
        if memories:
            for i, mem in enumerate(memories, 1):
                print(f"  {i:2}. {mem}")
        else:
            print("  Память пуста.")
        print("=" * 60)
        return True

    # --- /stats ---
    if cmd == "/stats":
        print(f"\n[СТАТИСТИКА]")
        print(f"  • Документы: {docs_collection.count()} чанков")
        print(f"  • Память: {memory_collection.count()} записей")
        try:
            all_docs = docs_collection.get()
            categories: Dict[str, int] = {}
            for meta in (all_docs.get("metadatas") or []):
                if meta and "filename" in meta:
                    fn = meta["filename"]
                    cat = fn.split("_")[0] if "_" in fn else fn
                    categories[cat] = categories.get(cat, 0) + 1
            if categories:
                print("  • Категории документов:")
                for cat, count in sorted(categories.items()):
                    print(f"    - {cat}: {count} чанков")
        except Exception as e:
            print(f"  • Ошибка анализа: {e}")
        return True

    # --- /clear ---
    if cmd == "/clear":
        confirm = input("\n[?] Очистить ВСЮ оперативную память? (y/N): ").strip()
        if confirm.lower() in ("y", "yes", "д", "да"):
            memory_collection.delete(where={})
            print("[KCA] Оперативная память очищена.")
        else:
            print("[KCA] Отменено.")
        return True

    # --- /stream ---
    if cmd == "/stream":
        STREAM_MODE = not STREAM_MODE
        state = "ВКЛЮЧЕН" if STREAM_MODE else "ВЫКЛЮЧЕН"
        print(f"\n[KCA] Потоковый режим: {state}")
        return True

    # --- /help ---
    if cmd == "/help":
        print_banner()
        return True

    # --- /plan ---
    if cmd.startswith("/plan"):
        args = cmd[5:].strip()
        if not args:
            print("[!] Укажите цель и срок: /plan <цель> <срок>")
            print("[i] Пример: /plan Создать прототип ноги к 1 июля")
            return True
        parts = args.rsplit(' ', 1)
        goal = parts[0]
        deadline = parts[1] if len(parts) > 1 else "через 1 месяц"
        result = tool_generate_plan(goal, deadline)
        print("\n" + "=" * 60)
        print("РЕЗУЛЬТАТ ПЛАНА:")
        print("=" * 60)
        print(result.strip())
        print("=" * 60)
        return True

    # --- /stress_test ---
    if cmd.startswith("/stress_test"):
        args = cmd[12:].strip()
        if not args:
            print("[!] Опишите идею: /stress_test <ваша идея>")
            print("[i] Пример: /stress_test Запустить производство в Германии")
            return True
        result = tool_stress_test(args)
        print("\n" + "=" * 60)
        print("РЕЗУЛЬТАТ СТРЕСС-ТЕСТА:")
        print("=" * 60)
        print(result.strip())
        print("=" * 60)
        return True

    # --- /self_audit ---
    if cmd.startswith("/self_audit"):
        print("[KCA] Запускаю самоанализ...")
        try:
            log_files = list(Path(OBSIDIAN_LOG_PATH).glob("KCA_Диалоги_*.md"))
            if log_files:
                latest_log = max(log_files, key=lambda f: f.stat().st_mtime)
                with open(latest_log, 'r', encoding='utf-8') as f:
                    log_content = f.read()
                log_entries = log_content.split('---')[-10:]
                audit_result = tool_self_audit(log_entries)
            else:
                audit_result = tool_self_audit(["Логи отсутствуют."])
        except Exception as e:
            print(f"[KCA] Ошибка чтения логов: {e}")
            audit_result = tool_self_audit([])

        print("\n" + "=" * 60)
        print("ОТЧЁТ САМОАУДИТА:")
        print("=" * 60)
        print(audit_result.strip())
        print("=" * 60)
        return True

    # --- /register_decision ---
    if cmd.startswith("/register_decision"):
        args = cmd[18:].strip()
        if not args:
            print("[!] Использование: /register_decision <решение> <причина>")
            return True
        save_to_memory(args, "решение")
        print(f"[KCA] Решение зафиксировано в памяти: {args[:80]}...")
        return True

    # --- /write_doc ---
    if cmd.startswith("/write_doc"):
        args = cmd[10:].strip()
        if not args:
            print("[!] Использование: /write_doc <путь/файл.md> <текст> [--overwrite]")
            return True
        overwrite = "--overwrite" in args
        clean = args.replace("--overwrite", "").strip()
        if " " not in clean:
            print("[!] Укажите путь и содержимое через пробел.")
            return True
        path_part, content_part = clean.split(" ", 1)
        mode = "overwrite" if overwrite else "append"
        result = tool_write_document(path_part, content_part, mode)
        print("\n" + "=" * 60)
        print("РЕЗУЛЬТАТ ЗАПИСИ:")
        print("=" * 60)
        print(result.strip())
        print("=" * 60)
        return True

    # --- /exit ---
    if cmd in ("/exit", "/quit"):
        print("\n[KCA] Завершение работы. Сохраняю память...")
        save_to_memory("Сессия KCA завершена", "система")
        return False

    # Неизвестная команда
    print(f"[?] Неизвестная команда: {cmd}")
    print("[i] Введите /help для списка доступных команд.")
    return True


# ============================================================
# ГЛАВНЫЙ ЦИКЛ
# ============================================================
def main():
    """Главный цикл KERN Core Assistant."""
    global STREAM_MODE, RUNNING
    STREAM_MODE = False

    # Автозагрузка
    if docs_collection.count() == 0:
        print("\n[KCA] База документов пуста. Загружаю...")
        load_corporate_docs()

    print_banner()

    session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_to_memory(f"Начата сессия KCA #{session_id}", "система")

    while RUNNING:
        try:
            user_input = input("\n[KERN] > ").strip()
            if not user_input:
                continue

            # Команды
            if user_input.startswith("/"):
                should_continue = handle_command(user_input)
                if not should_continue:
                    break
                continue

            # Обычный запрос
            print("\n[KCA] Обработка запроса...")
            response = generate_kca_response(user_input, stream=STREAM_MODE)

            if not STREAM_MODE:
                print("\n" + "=" * 60)
                print("KERN CORE ASSISTANT:")
                print("=" * 60)
                print(response.strip())
                print("=" * 60)

            log_interaction(user_input, response)

            # Авто-сохранение
            if any(w in user_input.lower() for w in ["помни", "запомни", "важно"]):
                save_to_memory(f"Обсуждение: {user_input[:200]}", "важное")

        except KeyboardInterrupt:
            print("\n[KCA] Прервано. Для выхода используйте /exit.")
        except EOFError:
            print("\n[KCA] Завершение сессии.")
            break
        except Exception as e:
            print(f"\n[KCA] Ошибка: {e}")
            save_to_memory(f"Ошибка: {str(e)[:100]}", "система")

    print("\n[KCA] До встречи! 👋")


# ============================================================
# ТОЧКА ВХОДА
# ============================================================
if __name__ == "__main__":
    try:
        model_list = ollama.list()
        models = getattr(model_list, 'models', model_list)

        available_models = []
        for m in models:
            if isinstance(m, dict):
                name = m.get('name', '')
            elif hasattr(m, 'model'):
                name = m.model
            else:
                name = str(m)
            if name:
                available_models.append(name)

        print(f"[✓] Ollama доступен. Моделей: {len(available_models)}")
        print(f"[i] Модели: {', '.join(available_models[:10])}")

        if MODEL_LLM not in available_models:
            print(f"\n[!] Модель {MODEL_LLM} не найдена.")
            print(f"[i] Установите: ollama pull {MODEL_LLM.split(':')[0]}")
            sys.exit(1)

        if MODEL_EMBED not in available_models:
            print(f"\n[!] Модель эмбеддингов {MODEL_EMBED} не найдена.")
            print(f"[i] Установите: ollama pull {MODEL_EMBED}")
            sys.exit(1)

        main()

    except Exception as e:
        print(f"\n[!] Ошибка подключения к Ollama: {e}")
        print("[i] Убедитесь, что Ollama запущен: ollama list")
        sys.exit(1)
