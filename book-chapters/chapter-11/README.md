# Chapter 11: Compensation Cycles, Incentives and Payroll Operations

**Part II: Functional HR Mastery**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch29_pay/`](../../chapters/ch29_pay)
  - [`chapters/ch29_pay/desk.py`](../../chapters/ch29_pay/desk.py)
  - [`chapters/ch29_pay/explain.py`](../../chapters/ch29_pay/explain.py)
  - [`chapters/ch29_pay/gratuity.py`](../../chapters/ch29_pay/gratuity.py)
  - [`chapters/ch29_pay/model_calc.py`](../../chapters/ch29_pay/model_calc.py)
  - [`chapters/ch29_pay/offers.py`](../../chapters/ch29_pay/offers.py)
  - [`chapters/ch29_pay/paygap.py`](../../chapters/ch29_pay/paygap.py)
  - [`chapters/ch29_pay/payslip.py`](../../chapters/ch29_pay/payslip.py)
  - [`chapters/ch29_pay/rules.py`](../../chapters/ch29_pay/rules.py)
  - [`chapters/ch29_pay/sectors.py`](../../chapters/ch29_pay/sectors.py)
  - [`chapters/ch29_pay/sheets.py`](../../chapters/ch29_pay/sheets.py)
  - [`chapters/ch29_pay/variance.py`](../../chapters/ch29_pay/variance.py)

### CHRO Decision Case Listings

- **Folder:** [`age-of-agentic-ai/ch11_wrong_pay/`](../../age-of-agentic-ai/ch11_wrong_pay)
  - [`age-of-agentic-ai/ch11_wrong_pay/01_the_rule_that_recomputes_every_line.py`](../../age-of-agentic-ai/ch11_wrong_pay/01_the_rule_that_recomputes_every_line.py)
  - [`age-of-agentic-ai/ch11_wrong_pay/02_recompute_every_line_route_every_unknown.py`](../../age-of-agentic-ai/ch11_wrong_pay/02_recompute_every_line_route_every_unknown.py)
  - [`age-of-agentic-ai/ch11_wrong_pay/03_the_note_guard_no_digit_without_a_slot.py`](../../age-of-agentic-ai/ch11_wrong_pay/03_the_note_guard_no_digit_without_a_slot.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch29_comp_cycle/`](../../companion/ch29_comp_cycle)
  - [`companion/ch29_comp_cycle/comp_cycle.py`](../../companion/ch29_comp_cycle/comp_cycle.py)
  - [`companion/ch29_comp_cycle/cycle_ext.py`](../../companion/ch29_comp_cycle/cycle_ext.py)
  - [`companion/ch29_comp_cycle/diagrams/flagship1_diagrams.py`](../../companion/ch29_comp_cycle/diagrams/flagship1_diagrams.py)
  - [`companion/ch29_comp_cycle/run_cycle.py`](../../companion/ch29_comp_cycle/run_cycle.py)
  - [`companion/ch29_comp_cycle/run_ext.py`](../../companion/ch29_comp_cycle/run_ext.py)
  - [`companion/ch29_comp_cycle/test_comp_cycle.py`](../../companion/ch29_comp_cycle/test_comp_cycle.py)
  - [`companion/ch29_comp_cycle/test_cycle_ext.py`](../../companion/ch29_comp_cycle/test_cycle_ext.py)
- **Folder:** [`companion/ch29_india_reconcile/`](../../companion/ch29_india_reconcile)
  - [`companion/ch29_india_reconcile/india_reconcile.py`](../../companion/ch29_india_reconcile/india_reconcile.py)
  - [`companion/ch29_india_reconcile/india_statutory_2026.py`](../../companion/ch29_india_reconcile/india_statutory_2026.py)
  - [`companion/ch29_india_reconcile/run_india_reconcile.py`](../../companion/ch29_india_reconcile/run_india_reconcile.py)
  - [`companion/ch29_india_reconcile/test_india_reconcile.py`](../../companion/ch29_india_reconcile/test_india_reconcile.py)
  - [`companion/ch29_india_reconcile/test_india_statutory_2026.py`](../../companion/ch29_india_reconcile/test_india_statutory_2026.py)
- **Folder:** [`companion/ch29_remittance_gate/`](../../companion/ch29_remittance_gate)
  - [`companion/ch29_remittance_gate/remittance_gate.py`](../../companion/ch29_remittance_gate/remittance_gate.py)
  - [`companion/ch29_remittance_gate/run_remittance_gate.py`](../../companion/ch29_remittance_gate/run_remittance_gate.py)
  - [`companion/ch29_remittance_gate/test_remittance_gate.py`](../../companion/ch29_remittance_gate/test_remittance_gate.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-11/run_chapter.py --list
python book-chapters/chapter-11/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch29_comp_cycle/test_comp_cycle.py
pytest -q companion/ch29_comp_cycle/test_cycle_ext.py
pytest -q companion/ch29_india_reconcile/test_india_reconcile.py
pytest -q companion/ch29_india_reconcile/test_india_statutory_2026.py
pytest -q companion/ch29_remittance_gate/test_remittance_gate.py
pytest -q tests/test_ch29_pay.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
