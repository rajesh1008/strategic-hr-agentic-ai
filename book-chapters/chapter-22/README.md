# Chapter 22: Agent Fabric, Context Engineering and Policy Engines

**Part IV: Enterprise HR Agent Engineering**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch03_agentic_systems/`](../../chapters/ch03_agentic_systems)
  - [`chapters/ch03_agentic_systems/action_ledger.py`](../../chapters/ch03_agentic_systems/action_ledger.py)
  - [`chapters/ch03_agentic_systems/cv_read.py`](../../chapters/ch03_agentic_systems/cv_read.py)
  - [`chapters/ch03_agentic_systems/hris.py`](../../chapters/ch03_agentic_systems/hris.py)
  - [`chapters/ch03_agentic_systems/loop.py`](../../chapters/ch03_agentic_systems/loop.py)
  - [`chapters/ch03_agentic_systems/permissions.py`](../../chapters/ch03_agentic_systems/permissions.py)
  - [`chapters/ch03_agentic_systems/same_task.py`](../../chapters/ch03_agentic_systems/same_task.py)
  - [`chapters/ch03_agentic_systems/tools.py`](../../chapters/ch03_agentic_systems/tools.py)
- **Folder:** [`chapters/ch15_guardrails/`](../../chapters/ch15_guardrails)
  - [`chapters/ch15_guardrails/assistant.py`](../../chapters/ch15_guardrails/assistant.py)
  - [`chapters/ch15_guardrails/entitle.py`](../../chapters/ch15_guardrails/entitle.py)
  - [`chapters/ch15_guardrails/leave.py`](../../chapters/ch15_guardrails/leave.py)
  - [`chapters/ch15_guardrails/leave_demo.py`](../../chapters/ch15_guardrails/leave_demo.py)
  - [`chapters/ch15_guardrails/matrix.py`](../../chapters/ch15_guardrails/matrix.py)
  - [`chapters/ch15_guardrails/oracle.py`](../../chapters/ch15_guardrails/oracle.py)
  - [`chapters/ch15_guardrails/policy.py`](../../chapters/ch15_guardrails/policy.py)
  - [`chapters/ch15_guardrails/regrade.py`](../../chapters/ch15_guardrails/regrade.py)
  - [`chapters/ch15_guardrails/sectors.py`](../../chapters/ch15_guardrails/sectors.py)
  - [`chapters/ch15_guardrails/share.py`](../../chapters/ch15_guardrails/share.py)
  - [`chapters/ch15_guardrails/testpack.py`](../../chapters/ch15_guardrails/testpack.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch13_context_gate/`](../../companion/ch13_context_gate)
  - [`companion/ch13_context_gate/context_gate.py`](../../companion/ch13_context_gate/context_gate.py)
  - [`companion/ch13_context_gate/test_context_gate.py`](../../companion/ch13_context_gate/test_context_gate.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-22/run_chapter.py --list
python book-chapters/chapter-22/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch13_context_gate/test_context_gate.py
pytest -q tests/test_ch03_agentic.py
pytest -q tests/test_ch15_guardrails.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
