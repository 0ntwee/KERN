[🇷🇺 Читать на русском](README_RU.md) | [🇬🇧 Read in English](README.md)

# KERN Witness

**Immutable blockchain-style event logger for autonomous systems.**

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

KERN Witness is a cryptographically secure, append-only event logging system designed for autonomous robotics, IoT devices, and safety-critical applications. Each log entry contains a cryptographic hash of the previous entry, creating an immutable chain that detects any tampering, deletion, or modification of records.

## Why KERN Witness?

Traditional text log files can be silently modified by attackers, corrupted by system failures, or manipulated by insiders. KERN Witness solves this by implementing a blockchain-style hash chain:

- **Tamper-evident:** Changing any single log entry breaks the entire subsequent hash chain.
- **Deletion-proof:** Removing any entry creates a detectable gap in the chain.
- **Offline-first:** Works without internet, cloud connectivity, or external dependencies.
- **Lightweight:** Pure Python implementation, no third-party dependencies beyond the standard library.
- **Transparent:** Open-source under AGPL-3.0, fully auditable by anyone.

## Use Cases

- **Autonomous Robotics:** Log mission events, sensor readings, and system states with cryptographic proof of integrity.
- **IoT Monitoring:** Record device telemetry in a way that cannot be retroactively altered.
- **Safety-Critical Systems:** Maintain audit trails for compliance (medical devices, industrial control, aviation).
- **Incident Forensics:** Prove exactly what happened, when, and in what order, even after a system compromise.

## Installation

Clone the repository and install it in editable mode:

```bash
git clone https://github.com/0ntwee/kern-witness.git
cd kern-witness
pip install -e .
```

## Quick Start

```python
from core.witness import Witness

# Initialize witness with a log file
witness = Witness("system_log.txt")

# Log events
witness.log("INFO", "SYSTEM", "System initialized")
witness.log("WARNING", "SENSOR", "Temperature above threshold: 85°C")
witness.log("CRITICAL", "SAFETY", "Emergency shutdown triggered")

# Verify integrity
is_valid, issues = witness.verify()
if is_valid:
    print("✓ Log integrity verified")
else:
    print(f"✗ Integrity issues detected: {issues}")
```

## How It Works

Each log entry follows this format:
```text
[timestamp] [level] [module] message | PREV: prev_hash | SIG: current_hash
```

The `current_hash` (SIG) is computed as:
```python
hash_input = f"[{timestamp}] [{level}] [{module}] {message}{prev_hash}"
current_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()[:16]
```

This creates a strict chain where:
- Entry 1: `SIG: hash1` (PREV: "GENESIS")
- Entry 2: `SIG: hash2` (PREV: hash1)
- Entry 3: `SIG: hash3` (PREV: hash2)

If anyone modifies Entry 2, its hash changes, immediately breaking the chain for Entry 3 and all subsequent entries.

## API Reference

### `Witness(filename: str, base_dir: Optional[str] = None)`
Initialize a witness instance.
- `filename`: Name of the log file (e.g., `"system_log.txt"`).
- `base_dir`: Optional directory path (defaults to current directory).

### `log(level: str, module: str, message: str) -> str`
Append a new event to the log.
- `level`: Event severity (`"INFO"`, `"DEBUG"`, `"WARNING"`, `"CRITICAL"`, `"ACTION"`, `"BEACON"`, `"MISSION"`, `"AUTH"`, `"SECURITY"`).
- `module`: Source module or component name.
- `message`: Event description.
- **Returns:** The cryptographic signature (hash) of this entry.

### `verify() -> Tuple[bool, list]`
Verify the integrity of the entire log chain.
- **Returns:** A tuple `(is_valid, issues)`. `is_valid` is `True` if the chain is intact. `issues` is a list of detected problems (empty if valid).

### `get_entries(level: Optional[str] = None, module: Optional[str] = None) -> list`
Retrieve log entries with optional filtering by level or module.
- **Returns:** List of dictionaries containing `timestamp`, `level`, `module`, `message`, and `signature`.

### `clear()`
Clear the log file and reset the chain. *Warning: This is a destructive operation intended for testing only.*

## Security Considerations

KERN Witness provides **cryptographic integrity**, not encryption or absolute prevention:
- ✅ Detects modification of any log entry.
- ✅ Detects deletion of any log entry.
- ✅ Detects reordering of entries.
- ❌ **Does not prevent reading logs:** Entries are stored in plaintext. Use disk encryption (e.g., LUKS) for confidentiality.
- ❌ **Does not prevent appending:** An attacker with file write permissions can add new fake entries. Mitigate this with strict OS-level file permissions (e.g., `chmod 400` or append-only file systems).
- ❌ **Does not prevent total file deletion:** Mitigate this by regularly syncing logs to a remote, trusted server.

## Part of KERN SYSTEMS

KERN Witness is a core component of the **KERN SYSTEMS** architecture, designed for autonomous systems that must operate reliably in extreme conditions without cloud connectivity.

**Philosophy:** *"ENGINEERED TO ENDURE"* — Built to survive where others fail.

## License

This project is licensed under the **AGPL-3.0 License**. We believe that transparency and auditability are the foundation of security for autonomous systems. See the [LICENSE](LICENSE) file for details.
```

После этого твой репозиторий будет выглядеть максимально профессионально и приветливо для любого разработчика, который на него зайдет!
