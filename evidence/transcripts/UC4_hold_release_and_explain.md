# Hold and release a batch with recorded reasons

Generated 2026-12-10 17:01 on Windows-10-10.0.26200-SP0, Python 3.10.11, interpreter `demo`. Fresh record file per run; the data is synthetic.

**Operator:** Hold T102 because the inspection is incomplete.

**Assistant** `[success]` `[demo]`: Batch T102 is now on hold. Reason: the inspection is incomplete

**Operator:** Can I mix T102 with T103?

**Assistant** `[failed]` `[demo]`: Batch T102 is on hold and cannot be mixed.

**Operator:** Why is T102 on hold?

**Assistant** `[success]` `[demo]`: Batch T102 is on hold. History: available; on hold (the inspection is incomplete).

**Operator:** Release T102 because inspection completed.

**Assistant** `[success]` `[demo]`: Batch T102 is now available. Reason: inspection completed

**Operator:** List batches on hold

**Assistant** `[success]` `[demo]`: No on hold batches found.

**Operator:** list all batches

**Assistant** `[success]` `[demo]`: 2 registered batch(es): T102 (polyester, 40 kg, available); T103 (cotton, 30 kg, available).
