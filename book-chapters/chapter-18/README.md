# Chapter 18: Evaluation Engineering: From Unit Checks to Business Outcomes

**Part III: Quantitative People Analytics and Evaluation Science**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch20_eval_pyramid/`](../../chapters/ch20_eval_pyramid)
  - [`chapters/ch20_eval_pyramid/day.py`](../../chapters/ch20_eval_pyramid/day.py)
  - [`chapters/ch20_eval_pyramid/graders.py`](../../chapters/ch20_eval_pyramid/graders.py)
  - [`chapters/ch20_eval_pyramid/judge.py`](../../chapters/ch20_eval_pyramid/judge.py)
  - [`chapters/ch20_eval_pyramid/outcome.py`](../../chapters/ch20_eval_pyramid/outcome.py)
  - [`chapters/ch20_eval_pyramid/regrade.py`](../../chapters/ch20_eval_pyramid/regrade.py)
  - [`chapters/ch20_eval_pyramid/sectors.py`](../../chapters/ch20_eval_pyramid/sectors.py)
  - [`chapters/ch20_eval_pyramid/suite.py`](../../chapters/ch20_eval_pyramid/suite.py)
  - [`chapters/ch20_eval_pyramid/unit.py`](../../chapters/ch20_eval_pyramid/unit.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch20_eval_contract/`](../../companion/ch20_eval_contract)
  - [`companion/ch20_eval_contract/eval_contract.py`](../../companion/ch20_eval_contract/eval_contract.py)
  - [`companion/ch20_eval_contract/test_eval_contract.py`](../../companion/ch20_eval_contract/test_eval_contract.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-18/run_chapter.py --list
python book-chapters/chapter-18/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch20_eval_contract/test_eval_contract.py
pytest -q tests/test_ch20_eval_pyramid.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
