# Chapter 28: AgentOps, Observability, Incidents and Continuous Monitoring

**Part V: Governance, Operations and Enterprise Implementation**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch23_monitoring/`](../../chapters/ch23_monitoring)
  - [`chapters/ch23_monitoring/canary.py`](../../chapters/ch23_monitoring/canary.py)
  - [`chapters/ch23_monitoring/drafter.py`](../../chapters/ch23_monitoring/drafter.py)
  - [`chapters/ch23_monitoring/drift.py`](../../chapters/ch23_monitoring/drift.py)
  - [`chapters/ch23_monitoring/feed.py`](../../chapters/ch23_monitoring/feed.py)
  - [`chapters/ch23_monitoring/foi.py`](../../chapters/ch23_monitoring/foi.py)
  - [`chapters/ch23_monitoring/incident.py`](../../chapters/ch23_monitoring/incident.py)
  - [`chapters/ch23_monitoring/inventory.py`](../../chapters/ch23_monitoring/inventory.py)
  - [`chapters/ch23_monitoring/pack.py`](../../chapters/ch23_monitoring/pack.py)
  - [`chapters/ch23_monitoring/quayfen.py`](../../chapters/ch23_monitoring/quayfen.py)

### CHRO Decision Case Listings

- **Folder:** [`age-of-agentic-ai/ch12_year_two/`](../../age-of-agentic-ai/ch12_year_two)
  - [`age-of-agentic-ai/ch12_year_two/02_mask_personal_data_before_any_model_call.py`](../../age-of-agentic-ai/ch12_year_two/02_mask_personal_data_before_any_model_call.py)
  - [`age-of-agentic-ai/ch12_year_two/04_stale_rules_fail_in_the_open.py`](../../age-of-agentic-ai/ch12_year_two/04_stale_rules_fail_in_the_open.py)
  - [`age-of-agentic-ai/ch12_year_two/05_one_wrapper_six_guards.py`](../../age-of-agentic-ai/ch12_year_two/05_one_wrapper_six_guards.py)
  - [`age-of-agentic-ai/ch12_year_two/06_the_exit_drill.py`](../../age-of-agentic-ai/ch12_year_two/06_the_exit_drill.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch35_programme_resilience/`](../../companion/ch35_programme_resilience)
  - [`companion/ch35_programme_resilience/appeals.py`](../../companion/ch35_programme_resilience/appeals.py)
  - [`companion/ch35_programme_resilience/assurance.py`](../../companion/ch35_programme_resilience/assurance.py)
  - [`companion/ch35_programme_resilience/diagrams.py`](../../companion/ch35_programme_resilience/diagrams.py)
  - [`companion/ch35_programme_resilience/pilot.py`](../../companion/ch35_programme_resilience/pilot.py)
  - [`companion/ch35_programme_resilience/release.py`](../../companion/ch35_programme_resilience/release.py)
  - [`companion/ch35_programme_resilience/resilience.py`](../../companion/ch35_programme_resilience/resilience.py)
  - [`companion/ch35_programme_resilience/run_t35.py`](../../companion/ch35_programme_resilience/run_t35.py)
  - [`companion/ch35_programme_resilience/t35_data.py`](../../companion/ch35_programme_resilience/t35_data.py)
  - [`companion/ch35_programme_resilience/t35_lifecycle.py`](../../companion/ch35_programme_resilience/t35_lifecycle.py)
  - [`companion/ch35_programme_resilience/tests/test_t35.py`](../../companion/ch35_programme_resilience/tests/test_t35.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-28/run_chapter.py --list
python book-chapters/chapter-28/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch35_programme_resilience/tests/test_t35.py
pytest -q tests/test_ch23_monitoring.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
