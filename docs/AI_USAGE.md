# AI assistance disclosure

The course brief allows AI-assisted coding if it is disclosed and every credited author can explain and defend the work. This file is the record. Each member must check it against what they actually did and correct it before submission.

| Area | Tool | How it was used | Reviewed by |
|---|---|---|---|
| Base application (`app.py`, `batches.py`, `conversation.py`, `interpretation.py`, first tests) | <PENDING: Wali to state whether AI was used and which tool> | Initial version shared through the group repository | Wali |
| Compatibility matrix, new intents, audit log, storage-error handling, UI rebuild, extra tests, evaluation script, helper scripts, docs, report draft | Kiro (AI coding assistant) | Prompted with the assignment PDF, the Prayogshala guide and the existing code. It wrote first drafts that were then run and tested | <PENDING: each member signs for the files they own> |
| Review fixes: multi-turn intake, natural confirmation, model-field checks, forward trace, JSON errors (commits 4a451ac, 4b0daa9) | <PENDING: Shreya to state whether AI was used and which tool> | Reviewed and extended the base code | Shreya Acharya |
| Model for the optional interpreter | Qwen3-4B-Instruct-2507 through Ollama | Runtime component. It only extracts fields from user text | Phanindra Sarma |

Prompts and use, in short: the assistant was asked to (1) review the shared code against the brief, (2) extend it with new intents and a compatibility matrix, (3) rebuild the UI so it works behind the lab proxy, (4) write tests, an evaluation harness and evidence scripts, (5) draft the report and docs from real outputs.

What was not generated: screenshots from Prayogshala, the Stream video, commit history, contribution timestamps and signatures. These come from the members.

All numbers in the report come from running the scripts in this repository. Sources used for background are listed in the report references.
