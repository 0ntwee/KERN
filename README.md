[🇷🇺 Читать на русском](README_RU.md) | [🇬🇧 Read in English](README.md)

# KERN SYSTEMS
> ENGINEERED TO ENDURE

Autonomous robotic platforms and a software ecosystem intended to operate in demanding environments without mandatory cloud infrastructure.

## Repository structure
- **`docs/`** — Architecture, platform concepts, engineering specifications, security principles and V&V records. Start with [KernOS architecture](docs/architecture.md), [project maturity statuses](docs/STATUS.md) and [licensing policy](docs/LICENSING.md).
- **`src/`** — Source code and early prototypes:
  - `kernOS/` — experimental software components; not a completed operating-system kernel.
  - `kern-witness/` — Witness-related software; guarantees must be checked against the exact revision.
- **`data/`** — Data-related scripts and configurations.
- **`legacy/`** — Archived versions, educational materials and drafts.

## Quick start (kern-witness)
```bash
cd src/kern-witness
pip install -e .
kern-witness test.log log -m "The system has been initialized" -l INFO -M CORE
kern-witness test.log verify
```

## Licensing
The root [LICENSE](LICENSE) contains GNU AGPL version 3 for the code covered by it. Other material categories may have separate file- or directory-level terms. See the [proposed licensing policy](docs/LICENSING.md). Do not assume that documentation, hardware designs, datasets or trademarks are automatically covered by the root software license.
