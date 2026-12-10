# Block a mix of incompatible fibres

Generated 2026-12-10 17:01 on Windows-10-10.0.26200-SP0, Python 3.10.11, interpreter `demo`. Fresh record file per run; the data is synthetic.

**Operator:** Register T101, 100% cotton, 50 kg.

**Assistant** `[success]` `[demo]`: Batch T101 registered as cotton. Intake weight: 50 kg. Status: available.

**Operator:** Can I mix T101 with T102?

**Assistant** `[failed]` `[demo]`: These batches are incompatible under the demo policy: T101 (cotton), T102 (polyester).

**Operator:** Mix T101 with T102.

**Assistant** `[failed]` `[demo]`: These batches are incompatible under the demo policy: T101 (cotton), T102 (polyester).

**Operator:** Can I mix T101 with T103?

**Assistant** `[success]` `[demo]`: Mix eligible: T101, T103 are available cotton batches.
