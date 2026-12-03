# Chapter 20: Shadow Mode, Canary Releases and the Five Delivery Gates

**Part III: Quantitative People Analytics and Evaluation Science**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch22_shadow_gates/`](../../chapters/ch22_shadow_gates)
  - [`chapters/ch22_shadow_gates/brief.py`](../../chapters/ch22_shadow_gates/brief.py)
  - [`chapters/ch22_shadow_gates/crew.py`](../../chapters/ch22_shadow_gates/crew.py)
  - [`chapters/ch22_shadow_gates/duration.py`](../../chapters/ch22_shadow_gates/duration.py)
  - [`chapters/ch22_shadow_gates/gates.py`](../../chapters/ch22_shadow_gates/gates.py)
  - [`chapters/ch22_shadow_gates/model.py`](../../chapters/ch22_shadow_gates/model.py)
  - [`chapters/ch22_shadow_gates/release.py`](../../chapters/ch22_shadow_gates/release.py)
  - [`chapters/ch22_shadow_gates/shadow.py`](../../chapters/ch22_shadow_gates/shadow.py)
  - [`chapters/ch22_shadow_gates/workforce.py`](../../chapters/ch22_shadow_gates/workforce.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch35_release_lab/`](../../companion/ch35_release_lab)
  - [`companion/ch35_release_lab/ci_local.py`](../../companion/ch35_release_lab/ci_local.py)
  - [`companion/ch35_release_lab/release_lab.py`](../../companion/ch35_release_lab/release_lab.py)
  - [`companion/ch35_release_lab/run_lab.py`](../../companion/ch35_release_lab/run_lab.py)
  - [`companion/ch35_release_lab/test_release_lab.py`](../../companion/ch35_release_lab/test_release_lab.py)
  - [`companion/ch35_release_lab/worker.py`](../../companion/ch35_release_lab/worker.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-20/run_chapter.py --list
python book-chapters/chapter-20/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch35_release_lab/test_release_lab.py
pytest -q tests/test_ch22_shadow_gates.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
