"""
Протокол «Свидетель» v2 — блокчейн-структура неизменяемого журнала с Lamport timestamps.
"""
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any


class Witness:
    VALID_LEVELS = {"INFO", "DEBUG", "WARNING", "CRITICAL", "ACTION", "BEACON", "MISSION", "AUTH", "SECURITY"}
    GENESIS_HASH = "GENESIS"

    def __init__(self, filename: str = "witness_log.txt", base_dir: Optional[str] = None):
        if base_dir:
            self.filepath = Path(base_dir) / filename
        else:
            self.filepath = Path(filename)
        self.last_hash = self._load_last_hash()
        self.lamport_counter = 0  # Lamport timestamp

    def _load_last_hash(self) -> str:
        if not self.filepath.exists():
            return self.GENESIS_HASH
        with open(self.filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines:
            return self.GENESIS_HASH
        last_line = lines[-1].strip()
        if " | SIG: " in last_line:
            # Extract SIG: part
            sig_part = last_line.rsplit(" | ", 1)[1]
            if sig_part.startswith("SIG: "):
                return sig_part[5:].strip()
        return self.GENESIS_HASH

    def log(self, level: str, module: str, message: str) -> str:
        if level not in self.VALID_LEVELS:
            raise ValueError(f"Недопустимый уровень: {level}")
        self.lamport_counter += 1
        lamport = self.lamport_counter
        wall_clock = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        raw_string = f"[{wall_clock}] [{level}] [{module}] {message}"
        hash_input = f"{raw_string}{self.last_hash}"
        current_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()[:16]
        final_entry = f"{raw_string} | LAMPORT: {lamport} | PREV: {self.last_hash} | SIG: {current_hash}\n"
        with open(self.filepath, "a", encoding="utf-8") as f:
            f.write(final_entry)
        self.last_hash = current_hash
        return current_hash

    def verify(self) -> Tuple[bool, List[str]]:
        if not self.filepath.exists():
            return False, ["Файл журнала не найден"]
        with open(self.filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines:
            return False, ["Журнал пуст"]
        issues = []
        prev_hash = self.GENESIS_HASH
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                issues.append(f"Строка {i}: пустая строка")
                continue
            # Expected format: [wall_clock] [level] [module] message | LAMPORT: <lamport> | PREV: <prev_hash> | SIG: <sig>
            parts = line.split(" | ")
            if len(parts) != 4:
                issues.append(f"Строка {i}: ожидалось 4 части, найдено {len(parts)}")
                continue
            raw_string = parts[0]
            lamport_part = parts[1]
            prev_part = parts[2]
            sig_part = parts[3]
            # Validate lamport_part
            if not lamport_part.startswith("LAMPORT: "):
                issues.append(f"Строка {i}: некорректный формат LAMPORT")
                continue
            lamport_str = lamport_part[9:].strip()
            if not lamport_str.isdigit():
                issues.append(f"Строка {i}: LAMPORT не является числом")
                continue
            # Validate prev_part
            if not prev_part.startswith("PREV: "):
                issues.append(f"Строка {i}: некорректный формат PREV")
                continue
            saved_prev_hash = prev_part[6:].strip()
            # Validate sig_part
            if not sig_part.startswith("SIG: "):
                issues.append(f"Строка {i}: некорректный формат SIG")
                continue
            saved_sig = sig_part[5:].strip()
            # Check chain
            if saved_prev_hash != prev_hash:
                issues.append(f"Строка {i}: разрыв цепочки! Ожидался PREV: {prev_hash}, найдено: {saved_prev_hash}")
            # Check signature
            hash_input = f"{raw_string}{saved_prev_hash}"
            calculated_sig = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()[:16]
            if calculated_sig != saved_sig:
                issues.append(f"Строка {i}: хеш не совпадает! Ожидался: {calculated_sig}, найдено: {saved_sig}")
            prev_hash = saved_sig
        return len(issues) == 0, issues

    def get_entries(self, level: Optional[str] = None, module: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.filepath.exists():
            return []
        entries = []
        with open(self.filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(" | ")
                if len(parts) != 4:
                    continue
                raw_string = parts[0]
                lamport_part = parts[1]
                prev_part = parts[2]
                sig_part = parts[3]
                # Parse lamport
                if not lamport_part.startswith("LAMPORT: "):
                    continue
                lamport_str = lamport_part[9:].strip()
                if not lamport_str.isdigit():
                    continue
                lamport = int(lamport_str)
                # Parse prev and sig (not needed for entry but we can store)
                if not prev_part.startswith("PREV: ") or not sig_part.startswith("SIG: "):
                    continue
                prev_hash = prev_part[6:].strip()
                signature = sig_part[5:].strip()
                # Parse raw_string: [wall_clock] [level] [module] message
                if not raw_string.startswith('[') or '] [' not in raw_string:
                    continue
                bracket_parts = raw_string.split('] [')
                if len(bracket_parts) < 3:
                    continue
                timestamp = bracket_parts[0].lstrip('[')
                entry_level = bracket_parts[1]
                module_and_message = bracket_parts[2]
                module_end = module_and_message.find('] ')
                if module_end == -1:
                    continue
                entry_module = module_and_message[:module_end]
                message = module_and_message[module_end + 2:]
                if level and entry_level != level:
                    continue
                if module and entry_module != module:
                    continue
                entries.append({
                    "timestamp": timestamp,
                    "level": entry_level,
                    "module": entry_module,
                    "message": message,
                    "lamport": lamport,
                    "prev_hash": prev_hash,
                    "signature": signature
                })
        # Entries are already in increasing lamport order due to log being append-only and lamport increasing.
        return entries

    def clear(self):
        self.filepath.write_text("", encoding="utf-8")
        self.last_hash = self.GENESIS_HASH
        self.lamport_counter = 0

    def get_genesis_hash(self) -> str:
        if not self.filepath.exists():
            return self.GENESIS_HASH
        with open(self.filepath, "r", encoding="utf-8") as f:
            first_line = f.readline().strip()
        if " | SIG: " in first_line:
            parts = first_line.split(" | ")
            if len(parts) >= 4:
                sig_part = parts[3]
                if sig_part.startswith("SIG: "):
                    return sig_part[5:].strip()
        return self.GENESIS_HASH

    def publish_head_hash(self, target: str) -> bool:
        """Публикация head-hash во внешний узел (заглушка для будущей реализации)."""
        # В будущем здесь будет сетевой вызов для отправки head_hash в target
        # Пока просто логируем и возвращаем True (успешно)
        head_hash = self.last_hash
        # We cannot use self.witness here because it would cause circular import.
        # Instead, we can log to a separate file or just print. But the method is a stub.
        # For now, we'll just return True without logging to avoid issues.
        # However, the requirement is to have the method as a stub.
        # We'll leave it as returning True.
        return True

    def __repr__(self):
        return f"Witness(filepath={self.filepath}, last_hash={self.last_hash[:8]}..., lamport={self.lamport_counter})"