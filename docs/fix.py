#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import sys
from pathlib import Path

# ==== НАСТРОЙКА ====
VAULT_DIR = Path(r"/home/ontwe/Документы/obsidian/KERN")   # <-- замени
DRY_RUN = False                              # True = только показать
# ===================


def build_known_notes(vault: Path):
    known = {}
    for p in vault.rglob("*.md"):
        t = p.stem
        d = t.split(" - ", 1)[0] if " - " in t else t
        known[t] = d
    return known


def normalize_leaf_links(text, known):
    def repl(m):
        inner = m.group(1)
        title = inner.split('|', 1)[0].strip() if '|' in inner else inner.strip()
        if title in known:
            return f"[[{title}|{known[title]}]]"
        return m.group(0)
    return re.sub(r'\[\[([^\[\]]+)\]\]', repl, text)


def collapse_nested(text):
    """[[ <leaf> ... | ... ]] -> <leaf>. Итеративно."""
    pattern = re.compile(
        r'\[\[\s*'
        r'(\[\[[^\[\]]+\]\])'
        r'[^\[\]]*'
        r'\|'
        r'[^\[\]]*'
        r'\]\]'
    )
    prev = None
    while prev != text:
        prev = text
        text = pattern.sub(r'\1', text)
    return text


def collapse_chains(text, known):
    """L (filler L)+ -> L. Filler без '[' и ']'."""
    for title, display in known.items():
        L = f"[[{title}|{display}]]"
        suffix = title.split(" - ", 1)[1] if " - " in title else None
        parts = [r'\s+', r'[-–—]', r'[(),:;.]', r'\|']
        if suffix:
            s = re.escape(suffix)
            parts.append(r'(?<![а-яА-ЯёЁa-zA-Z])' + s + r'(?![а-яА-ЯёЁa-zA-Z])')
        filler = '(?:' + '|'.join(parts) + ')+'
        pat = re.compile(re.escape(L) + r'(?:' + filler + re.escape(L) + r')+')
        prev = None
        while prev != text:
            prev = text
            text = pat.sub(L, text)
    return text


def cleanup_leftovers(text, known):
    for title, display in known.items():
        L = f"[[{title}|{display}]]"
        suffix = title.split(" - ", 1)[1] if " - " in title else None
        if suffix:
            text = re.sub(
                re.escape(L) + r'\s*[-–—]\s*' + re.escape(suffix) + r'\b',
                L, text
            )
    text = re.sub(r'  +', ' ', text)
    return text


def remove_excess_parens(line: str) -> str:
    """Если в строке ')' больше, чем '(', убрать лишние ')' сразу после ']]'."""
    opens = line.count('(')
    closes = line.count(')')
    if closes <= opens:
        return line
    excess = closes - opens
    out = []
    i = 0
    n = len(line)
    while i < n:
        if excess > 0 and line[i:i+2] == ']]':
            out.append(']]')
            i += 2
            while i < n and line[i] == ')' and excess > 0:
                excess -= 1
                i += 1
        else:
            out.append(line[i])
            i += 1
    return ''.join(out)


def remove_dangling_letter(line: str) -> str:
    """Убрать одну букву, прилипшую сразу после ']]'."""
    return re.sub(
        r'(\]\])([а-яА-ЯёЁa-zA-Z])(?![а-яА-ЯёЁa-zA-Z0-9])',
        r'\1', line
    )


def brackets_balanced(text: str) -> bool:
    return text.count('[[') == text.count(']]')


def fix_line(line, known):
    if '[[' not in line:
        return line
    original = line
    line = normalize_leaf_links(line, known)
    line = collapse_nested(line)
    line = collapse_chains(line, known)
    line = cleanup_leftovers(line, known)
    line = remove_excess_parens(line)       # <-- НОВОЕ
    line = remove_dangling_letter(line)     # <-- НОВОЕ
    if not brackets_balanced(line):
        return original
    return line


def fix_text(text, known):
    return '\n'.join(fix_line(l, known) for l in text.split('\n'))


def main():
    if not VAULT_DIR.exists():
        sys.exit(f"Папка не найдена: {VAULT_DIR}")
    known = build_known_notes(VAULT_DIR)
    if not known:
        sys.exit("Не найдено ни одного .md файла.")
    changed = 0
    for path in VAULT_DIR.rglob("*.md"):
        original = path.read_text(encoding='utf-8')
        fixed = fix_text(original, known)
        if fixed == original:
            continue
        changed += 1
        print(f"\n=== {path} ===")
        for i, (a, b) in enumerate(zip(original.split('\n'), fixed.split('\n')), 1):
            if a != b:
                print(f"  строка {i}:")
                print(f"    - {a}")
                print(f"    + {b}")
        if not DRY_RUN:
            backup = path.with_suffix(path.suffix + '.bak')
            if not backup.exists():
                backup.write_text(original, encoding='utf-8')
            path.write_text(fixed, encoding='utf-8')
    print(f"\n{'[DRY-RUN] ' if DRY_RUN else ''}Файлов затронуто: {changed}")


if __name__ == "__main__":
    main()
