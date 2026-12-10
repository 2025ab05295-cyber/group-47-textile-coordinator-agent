# Negative and edge inputs

Generated 2026-12-10 17:01 on Windows-10-10.0.26200-SP0, Python 3.10.11, interpreter `demo`. Fresh record file per run; the data is synthetic.

**Operator:** Register T101, 50 kg.

**Assistant** `[clarification]` `[demo]`: I have T101, 50 kg. Please add the fibre percentages (or say the composition is unknown).

**Operator:** Register T101, 100% cotton, -50 kg.

**Assistant** `[failed]` `[demo]`: Enter a finite, positive intake weight in kg.

**Operator:** Register T101, 60% cotton, 50 kg.

**Assistant** `[failed]` `[demo]`: Fibre percentages must total 100%. Please check the composition.

**Operator:** Can I mix T103 with T999?

**Assistant** `[failed]` `[demo]`: Batch T999 was not found. Please check the ID.

**Operator:** Mix these

**Assistant** `[clarification]` `[demo]`: Which batches should I use? Provide at least two distinct batch IDs.

**Operator:** Please order 500 kg of cotton from the supplier

**Assistant** `[clarification]` `[demo]`: Try registering a batch, checking a mix, putting a batch on hold, asking for a batch status, or tracing an output lot.

**Operator:** Confirm

**Assistant** `[clarification]` `[session]`: There is no output lot awaiting confirmation.

**Operator:** Hold T102

**Assistant** `[clarification]` `[demo]`: Please specify one batch ID, hold/reject/release, and the reason.
