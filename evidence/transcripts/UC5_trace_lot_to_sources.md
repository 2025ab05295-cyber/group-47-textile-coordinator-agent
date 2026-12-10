# Trace an output lot back to its intake batches

Generated 2026-12-10 17:01 on Windows-10-10.0.26200-SP0, Python 3.10.11, interpreter `demo`. Fresh record file per run; the data is synthetic.

**Operator:** Register T101, 100% cotton, 50 kg.

**Assistant** `[success]` `[demo]`: Batch T101 registered as cotton. Intake weight: 50 kg. Status: available.

**Operator:** Create an output lot from T101 and T103.

**Assistant** `[pending_approval]` `[demo]`: Confirm creation of a simulated output lot from T101, T103? Reply Confirm (or yes) or Cancel (or no).

**Operator:** Cancel

**Assistant** `[success]` `[session]`: Output lot creation cancelled.

**Operator:** Create an output lot from T101 and T103.

**Assistant** `[pending_approval]` `[demo]`: Confirm creation of a simulated output lot from T101, T103? Reply Confirm (or yes) or Cancel (or no).

**Operator:** Confirm

**Assistant** `[simulated]` `[session]`: Simulated output lot LOT-001 recorded from T101, T103. Source batches are now consumed, with their original intake weights preserved.

**Operator:** Where did that lot come from?

**Assistant** `[success]` `[demo]`: LOT-001 traces back to T101 (50 kg received), T103 (30 kg received). Total original input weight: 80 kg.

*(server restarted, new session, same record file)*

**Operator:** Trace LOT-001

**Assistant** `[success]` `[demo]`: LOT-001 traces back to T101 (50 kg received), T103 (30 kg received). Total original input weight: 80 kg.

**Operator:** Trace T101

**Assistant** `[success]` `[demo]`: T101 (50 kg received 2026-12-10) was consumed into LOT-001 (simulated, 80 kg total input).
