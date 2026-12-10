# Register intake batches and classify them

Generated 2026-12-10 17:01 on Windows-10-10.0.26200-SP0, Python 3.10.11, interpreter `demo`. Fresh record file per run; the data is synthetic.

**Operator:** Register T101, 100% cotton, 50 kg.

**Assistant** `[success]` `[demo]`: Batch T101 registered as cotton. Intake weight: 50 kg. Status: available.

**Operator:** Register T104, unknown composition, 10 kg.

**Assistant** `[success]` `[demo]`: Batch T104 registered as unknown. Intake weight: 10 kg. Status: on hold. Fibre composition is unknown.

**Operator:** Register T105, 70% cotton and 30% polyester, 15 kg.

**Assistant** `[success]` `[demo]`: Batch T105 registered as blend. Intake weight: 15 kg. Status: available.

**Operator:** Register T106, 20 kg.

**Assistant** `[clarification]` `[demo]`: I have T106, 20 kg. Please add the fibre percentages (or say the composition is unknown).

**Operator:** 100% polyester

**Assistant** `[success]` `[demo]`: Batch T106 registered as polyester. Intake weight: 20 kg. Status: available.

**Operator:** What is the status of T104?

**Assistant** `[success]` `[demo]`: Batch T104: unknown (unknown composition), 10 kg received, status on hold.
