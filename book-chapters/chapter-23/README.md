# Chapter 23: Identity, Data Boundaries, Build-or-Buy and Enterprise Integration

**Part IV: Enterprise HR Agent Engineering**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch18_boundaries/`](../../chapters/ch18_boundaries)
  - [`chapters/ch18_boundaries/coaching.py`](../../chapters/ch18_boundaries/coaching.py)
  - [`chapters/ch18_boundaries/cvscreen.py`](../../chapters/ch18_boundaries/cvscreen.py)
  - [`chapters/ch18_boundaries/monitoring.py`](../../chapters/ch18_boundaries/monitoring.py)
  - [`chapters/ch18_boundaries/retention.py`](../../chapters/ch18_boundaries/retention.py)
  - [`chapters/ch18_boundaries/steered.py`](../../chapters/ch18_boundaries/steered.py)
  - [`chapters/ch18_boundaries/tickets.py`](../../chapters/ch18_boundaries/tickets.py)
  - [`chapters/ch18_boundaries/transfers.py`](../../chapters/ch18_boundaries/transfers.py)
- **Folder:** [`chapters/ch19_build_buy/`](../../chapters/ch19_build_buy)
  - [`chapters/ch19_build_buy/clauses.py`](../../chapters/ch19_build_buy/clauses.py)
  - [`chapters/ch19_build_buy/diligence.py`](../../chapters/ch19_build_buy/diligence.py)
  - [`chapters/ch19_build_buy/exit_check.py`](../../chapters/ch19_build_buy/exit_check.py)
  - [`chapters/ch19_build_buy/fewshot.py`](../../chapters/ch19_build_buy/fewshot.py)
  - [`chapters/ch19_build_buy/harness.py`](../../chapters/ch19_build_buy/harness.py)
  - [`chapters/ch19_build_buy/history.py`](../../chapters/ch19_build_buy/history.py)
  - [`chapters/ch19_build_buy/matrix.py`](../../chapters/ch19_build_buy/matrix.py)
  - [`chapters/ch19_build_buy/sectors.py`](../../chapters/ch19_build_buy/sectors.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch13_context_gate/`](../../companion/ch13_context_gate)
  - [`companion/ch13_context_gate/context_gate.py`](../../companion/ch13_context_gate/context_gate.py)
  - [`companion/ch13_context_gate/test_context_gate.py`](../../companion/ch13_context_gate/test_context_gate.py)
- **Folder:** [`companion/ch13_hris_contract/`](../../companion/ch13_hris_contract)
  - [`companion/ch13_hris_contract/hris_contract.py`](../../companion/ch13_hris_contract/hris_contract.py)
  - [`companion/ch13_hris_contract/protocol_sandbox.py`](../../companion/ch13_hris_contract/protocol_sandbox.py)
  - [`companion/ch13_hris_contract/run_hris.py`](../../companion/ch13_hris_contract/run_hris.py)
  - [`companion/ch13_hris_contract/test_hris_contract.py`](../../companion/ch13_hris_contract/test_hris_contract.py)
  - [`companion/ch13_hris_contract/test_protocol_sandbox.py`](../../companion/ch13_hris_contract/test_protocol_sandbox.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-23/run_chapter.py --list
python book-chapters/chapter-23/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch13_context_gate/test_context_gate.py
pytest -q companion/ch13_hris_contract/test_hris_contract.py
pytest -q companion/ch13_hris_contract/test_protocol_sandbox.py
pytest -q tests/test_ch18_boundaries.py
pytest -q tests/test_ch19_build_buy.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
