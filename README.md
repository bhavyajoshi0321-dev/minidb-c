# MiniDB · The Record Room

A C17 append-only key/value storage engine by Bhavya Joshi. No SQLite, external C libraries, or hosted database. [Open the read-only browser demo](https://bhavyajoshi0321-dev.github.io/minidb-c/) to follow a hash collision, count record reads side by side, or inspect the encoded bytes. The browser models native logic on a fixed fixture; it does not execute C or benchmark speed.

![MiniDB lookup and byte ledger](screenshots/minidb-1440.png)

## Run

Requires a C17 compiler and Make. Python 3 is only needed for tests.

```sh
make
./minidb init sample.db
./minidb put sample.db 42 hello
./minidb get sample.db 42
./minidb scan sample.db 42
make test
./minidb bench
```

To serve the static demo locally, run `python -m http.server 8080 --directory docs` and open http://localhost:8080. To run its browser checks: `pip install playwright`, `python -m playwright install chromium`, then `python tests/browser.py`.

## File layout

| Field | Bytes | Encoding |
|---|---:|---|
| File magic | 8, once | ASCII `MINIDB01` |
| Key | 4 | unsigned, little-endian |
| Payload length | 4 | unsigned, little-endian |
| Checksum | 4 | FNV-1a over key, length and payload, little-endian |
| Payload | 0–4,096 | exactly the stated length |

On open, MiniDB validates the log and rebuilds a fixed 32,768-slot linear-probing index of byte offsets. It supports up to 16,384 records. Indexed reads seek to the record; scans walk the same file in insertion order. Duplicate keys are rejected without changing the file. Exit codes: 0 success, 1 file/validation/rejection error, 2 usage error, 3 missing key.

This is single-process storage with no deletes, transactions, compaction or recovery. A partial trailing record is rejected rather than repaired; truncation on a complete record boundary cannot be detected. A checksum is not authentication. `fflush` is not a guarantee of persistence after a power loss. The CLI accepts text values.

## Benchmark and verification

`bench` inserts 4,000 records and runs 2,000 deterministic queries through each method against the same open file. It excludes index rebuild, runs indexed first, and reports CPU seconds from `clock()`. Each method should return 1,601 hits. Timings vary with machine and cache state and do not describe full CLI startup performance. The Linux CI run prints the CPU model, compiler version, flags, and both results.

CI includes native Linux, macOS, and Windows builds, Linux AddressSanitizer/UndefinedBehaviorSanitizer, and a desktop/mobile browser suite. The native fixture test checks the same encoded record shown in the browser demo.
