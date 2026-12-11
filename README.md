[🇷🇺 Читать на русском](README_RU.md) | [🇬🇧 Read in English](README.md)

# KERN SYSTEMS
> ENGINEERED TO ENDURE

KERN SYSTEMS is an evolving engineering project focused on autonomous systems, software infrastructure and robotic platforms.

This repository contains architectural concepts, technical specifications, research materials and experimental software implementations.

Experimental implementations are independent research artifacts. They are not necessarily reference implementations of the target architecture and may evolve, be restructured or be discontinued as research progresses.

A documented feature or architectural requirement does not imply that it has been implemented, tested or accepted.

## Repository structure
- **`docs/`** — Architecture, requirements, platform concepts, engineering specifications, security principles and V&V records. Start with [KernOS architecture](docs/architecture.md), [project maturity statuses](docs/STATUS.md) and [licensing policy](docs/LICENSING.md).
- **`src/kernOS/`** — Primary documented location of the current experimental Python implementations and research prototypes.
- **`src/OS/`** — A retained duplicate tree; at the time of this revision its tracked contents are identical to `src/kernOS/`. The repository documentation uses `src/kernOS/` as the primary path. The duplicate is preserved pending a separate history/reference review.
- **`legacy/`** — Historical implementations, educational materials and drafts.
- **`data/`** — Reserved for project data; no independent datasets are currently provided.

## Quick start

There is currently no general installation procedure for this repository. Individual experimental components may have their own dependencies and execution instructions. Consult the documentation accompanying a component before running it.

The Python code in this repository should be treated as experimental software, not as a completed KernOS distribution or a reference implementation of the target architecture.

## Licensing
The root [LICENSE](LICENSE) contains GNU AGPL version 3 for the code covered by it. Other material categories may have separate file- or directory-level terms. See the [proposed licensing policy](docs/LICENSING.md). Do not assume that documentation, hardware designs, datasets or trademarks are automatically covered by the root software license.
