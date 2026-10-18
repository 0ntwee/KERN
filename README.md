[🇷🇺 Читать на русском](README_RU.md) | [🇬🇧 Read in English](README.md)

# KERN SYSTEMS
> ENGINEERED TO ENDURE

Autonomous robotic platforms and a software ecosystem designed to operate in extreme conditions without relying on cloud infrastructure.

## 🏗️ Repository Structure
This repository uses a Monorepo architecture to synchronize code, documentation, and configurations:

- **`docs/`** — Complete architectural documentation (Istok Standard, platform specifications M-1...M-5, ethical charter).
- **`src/`** — Source code:
  - `kernOS/` — The operating system kernel of the platforms.
  - `kern-witness/` — A cryptographically immutable event log (blockchain-style logger).
- **`data/`** — Scripts and configurations for working with data (the heavy data itself is ignored via `.gitignore`).
- **`legacy/`** — Archival versions, educational materials, and drafts.

## 🚀 Quick start (kern-witness)
```bash
cd src/kern-witness
pip install -e .
kern-witness test.log log -m "The system has been initialized" -l INFO -M CORE
kern-witness test.log verify
```

## 📜 License
This project is distributed under the **AGPL-3.0** license. We believe that transparency and the possibility of auditing are the foundation of the security of autonomous systems.
