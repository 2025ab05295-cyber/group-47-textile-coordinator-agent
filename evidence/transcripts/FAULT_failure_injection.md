# Failure injection

Generated 2026-12-10 17:01 on Windows-10-10.0.26200-SP0, Python 3.10.11, interpreter `demo`. Fresh record file per run; the data is synthetic.

*Fault 1: disk write fails while registering*

**Operator:** write failure: Register T101, 100% cotton, 50 kg.

**Assistant** `[failed]` `[demo]`: The record file could not be written. Nothing was changed.

**Operator:** after the failure: What is the status of T101?

**Assistant** `[failed]` `[demo]`: Batch T101 was not found. Please check the ID.

*Fault 2: record file becomes damaged*

**Operator:** damaged file: List all batches

**Assistant** `[failed]` `[demo]`: The record file is unavailable or damaged. Nothing was changed.

*Fault 3: model server unreachable (only meaningful in ollama mode)*

**Operator:** model down: Can I mix T102 and T103?

**Assistant** `[failed]` `[fallback]`: These batches are incompatible under the demo policy: T102 (polyester), T103 (cotton).
