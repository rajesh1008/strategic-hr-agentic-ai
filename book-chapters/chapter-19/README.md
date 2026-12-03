# Chapter 19: Fairness Testing That Survives Scrutiny

**Part III: Quantitative People Analytics and Evaluation Science**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch21_fairness/`](../../chapters/ch21_fairness)
  - [`chapters/ch21_fairness/counterfactual.py`](../../chapters/ch21_fairness/counterfactual.py)
  - [`chapters/ch21_fairness/fairness.py`](../../chapters/ch21_fairness/fairness.py)
  - [`chapters/ch21_fairness/fieldnote.py`](../../chapters/ch21_fairness/fieldnote.py)
  - [`chapters/ch21_fairness/record.py`](../../chapters/ch21_fairness/record.py)
  - [`chapters/ch21_fairness/sectors.py`](../../chapters/ch21_fairness/sectors.py)
  - [`chapters/ch21_fairness/selfid.py`](../../chapters/ch21_fairness/selfid.py)
  - [`chapters/ch21_fairness/versions.py`](../../chapters/ch21_fairness/versions.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch27_31_inclusion_market/`](../../companion/ch27_31_inclusion_market)
  - [`companion/ch27_31_inclusion_market/lab.py`](../../companion/ch27_31_inclusion_market/lab.py)
  - [`companion/ch27_31_inclusion_market/privacy_release_guard.py`](../../companion/ch27_31_inclusion_market/privacy_release_guard.py)
  - [`companion/ch27_31_inclusion_market/test_lab.py`](../../companion/ch27_31_inclusion_market/test_lab.py)
  - [`companion/ch27_31_inclusion_market/test_privacy_release_guard.py`](../../companion/ch27_31_inclusion_market/test_privacy_release_guard.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-19/run_chapter.py --list
python book-chapters/chapter-19/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch27_31_inclusion_market/test_lab.py
pytest -q companion/ch27_31_inclusion_market/test_privacy_release_guard.py
pytest -q tests/test_ch21_fairness.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
