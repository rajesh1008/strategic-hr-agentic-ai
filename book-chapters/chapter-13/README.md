# Chapter 13: India HR, Global Operations and Regional Labour Regimes

**Part II: Functional HR Mastery**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch09_gulf_asia/`](../../chapters/ch09_gulf_asia)
  - [`chapters/ch09_gulf_asia/data/make_ghafline_wps.py`](../../chapters/ch09_gulf_asia/data/make_ghafline_wps.py)
  - [`chapters/ch09_gulf_asia/model_count.py`](../../chapters/ch09_gulf_asia/model_count.py)
  - [`chapters/ch09_gulf_asia/quota.py`](../../chapters/ch09_gulf_asia/quota.py)
  - [`chapters/ch09_gulf_asia/transfers.py`](../../chapters/ch09_gulf_asia/transfers.py)
  - [`chapters/ch09_gulf_asia/wps.py`](../../chapters/ch09_gulf_asia/wps.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch29_india_reconcile/`](../../companion/ch29_india_reconcile)
  - [`companion/ch29_india_reconcile/india_reconcile.py`](../../companion/ch29_india_reconcile/india_reconcile.py)
  - [`companion/ch29_india_reconcile/india_statutory_2026.py`](../../companion/ch29_india_reconcile/india_statutory_2026.py)
  - [`companion/ch29_india_reconcile/run_india_reconcile.py`](../../companion/ch29_india_reconcile/run_india_reconcile.py)
  - [`companion/ch29_india_reconcile/test_india_reconcile.py`](../../companion/ch29_india_reconcile/test_india_reconcile.py)
  - [`companion/ch29_india_reconcile/test_india_statutory_2026.py`](../../companion/ch29_india_reconcile/test_india_statutory_2026.py)
- **Folder:** [`companion/ch29_compliance_rules/`](../../companion/ch29_compliance_rules)
  - [`companion/ch29_compliance_rules/payroll_rules.py`](../../companion/ch29_compliance_rules/payroll_rules.py)
  - [`companion/ch29_compliance_rules/run_rules.py`](../../companion/ch29_compliance_rules/run_rules.py)
  - [`companion/ch29_compliance_rules/test_payroll_rules.py`](../../companion/ch29_compliance_rules/test_payroll_rules.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-13/run_chapter.py --list
python book-chapters/chapter-13/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch29_india_reconcile/test_india_reconcile.py
pytest -q companion/ch29_india_reconcile/test_india_statutory_2026.py
pytest -q companion/ch29_compliance_rules/test_payroll_rules.py
pytest -q tests/test_ch09_gulf_asia.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
