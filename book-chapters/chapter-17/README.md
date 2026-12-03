# Chapter 17: People Analytics, Causal Inference, Uplift and Decision Science

**Part III: Quantitative People Analytics and Evaluation Science**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch28_people_analytics/`](../../chapters/ch28_people_analytics)
  - [`chapters/ch28_people_analytics/analyst_agent.py`](../../chapters/ch28_people_analytics/analyst_agent.py)
  - [`chapters/ch28_people_analytics/base_rates.py`](../../chapters/ch28_people_analytics/base_rates.py)
  - [`chapters/ch28_people_analytics/causal.py`](../../chapters/ch28_people_analytics/causal.py)
  - [`chapters/ch28_people_analytics/decision_brief.py`](../../chapters/ch28_people_analytics/decision_brief.py)
  - [`chapters/ch28_people_analytics/sectors.py`](../../chapters/ch28_people_analytics/sectors.py)
  - [`chapters/ch28_people_analytics/world.py`](../../chapters/ch28_people_analytics/world.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch28_31_quant_lab/`](../../companion/ch28_31_quant_lab)
  - [`companion/ch28_31_quant_lab/advanced_quant_extensions.py`](../../companion/ch28_31_quant_lab/advanced_quant_extensions.py)
  - [`companion/ch28_31_quant_lab/quant_lab.py`](../../companion/ch28_31_quant_lab/quant_lab.py)
  - [`companion/ch28_31_quant_lab/test_advanced_quant_extensions.py`](../../companion/ch28_31_quant_lab/test_advanced_quant_extensions.py)
  - [`companion/ch28_31_quant_lab/test_quant_lab.py`](../../companion/ch28_31_quant_lab/test_quant_lab.py)
- **Folder:** [`companion/ch28_31_causal_measurement/`](../../companion/ch28_31_causal_measurement)
  - [`companion/ch28_31_causal_measurement/lab.py`](../../companion/ch28_31_causal_measurement/lab.py)
  - [`companion/ch28_31_causal_measurement/test_lab.py`](../../companion/ch28_31_causal_measurement/test_lab.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-17/run_chapter.py --list
python book-chapters/chapter-17/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch28_31_quant_lab/test_advanced_quant_extensions.py
pytest -q companion/ch28_31_quant_lab/test_quant_lab.py
pytest -q companion/ch28_31_causal_measurement/test_lab.py
pytest -q tests/test_ch28_people_analytics.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
