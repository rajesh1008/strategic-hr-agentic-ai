# Chapter 3: HR Operating Models, Economics and Transformation Strategy

**Part I: Strategic HR and AI Transformation**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch02_strategic_hr/`](../../chapters/ch02_strategic_hr)
  - [`chapters/ch02_strategic_hr/cfo_note.py`](../../chapters/ch02_strategic_hr/cfo_note.py)
  - [`chapters/ch02_strategic_hr/econ.py`](../../chapters/ch02_strategic_hr/econ.py)
  - [`chapters/ch02_strategic_hr/numbers.py`](../../chapters/ch02_strategic_hr/numbers.py)
  - [`chapters/ch02_strategic_hr/workforce_economics.py`](../../chapters/ch02_strategic_hr/workforce_economics.py)
- **Folder:** [`chapters/ch08_global_ops/`](../../chapters/ch08_global_ops)
  - [`chapters/ch08_global_ops/handoff.py`](../../chapters/ch08_global_ops/handoff.py)
  - [`chapters/ch08_global_ops/opsmap.py`](../../chapters/ch08_global_ops/opsmap.py)
  - [`chapters/ch08_global_ops/sow_reader.py`](../../chapters/ch08_global_ops/sow_reader.py)
  - [`chapters/ch08_global_ops/transition.py`](../../chapters/ch08_global_ops/transition.py)
- **Folder:** [`chapters/ch34_operating_model/`](../../chapters/ch34_operating_model)
  - [`chapters/ch34_operating_model/ask.py`](../../chapters/ch34_operating_model/ask.py)
  - [`chapters/ch34_operating_model/charter.py`](../../chapters/ch34_operating_model/charter.py)
  - [`chapters/ch34_operating_model/owners.py`](../../chapters/ch34_operating_model/owners.py)
  - [`chapters/ch34_operating_model/sizing.py`](../../chapters/ch34_operating_model/sizing.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch08_24_service_roster/`](../../companion/ch08_24_service_roster)
  - [`companion/ch08_24_service_roster/service_roster.py`](../../companion/ch08_24_service_roster/service_roster.py)
  - [`companion/ch08_24_service_roster/test_service_roster.py`](../../companion/ch08_24_service_roster/test_service_roster.py)
- **Folder:** [`companion/ch13_34_platform_economics/`](../../companion/ch13_34_platform_economics)
  - [`companion/ch13_34_platform_economics/lab.py`](../../companion/ch13_34_platform_economics/lab.py)
  - [`companion/ch13_34_platform_economics/test_lab.py`](../../companion/ch13_34_platform_economics/test_lab.py)
- **Folder:** [`companion/ch34_operating_model_economics/`](../../companion/ch34_operating_model_economics)
  - [`companion/ch34_operating_model_economics/crosswalk.py`](../../companion/ch34_operating_model_economics/crosswalk.py)
  - [`companion/ch34_operating_model_economics/diagrams.py`](../../companion/ch34_operating_model_economics/diagrams.py)
  - [`companion/ch34_operating_model_economics/economics.py`](../../companion/ch34_operating_model_economics/economics.py)
  - [`companion/ch34_operating_model_economics/erlang.py`](../../companion/ch34_operating_model_economics/erlang.py)
  - [`companion/ch34_operating_model_economics/human_route.py`](../../companion/ch34_operating_model_economics/human_route.py)
  - [`companion/ch34_operating_model_economics/latency.py`](../../companion/ch34_operating_model_economics/latency.py)
  - [`companion/ch34_operating_model_economics/mcda.py`](../../companion/ch34_operating_model_economics/mcda.py)
  - [`companion/ch34_operating_model_economics/ownership.py`](../../companion/ch34_operating_model_economics/ownership.py)
  - [`companion/ch34_operating_model_economics/run_t34.py`](../../companion/ch34_operating_model_economics/run_t34.py)
  - [`companion/ch34_operating_model_economics/t34_data.py`](../../companion/ch34_operating_model_economics/t34_data.py)
  - [`companion/ch34_operating_model_economics/tests/test_t34.py`](../../companion/ch34_operating_model_economics/tests/test_t34.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-03/run_chapter.py --list
python book-chapters/chapter-03/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch08_24_service_roster/test_service_roster.py
pytest -q companion/ch13_34_platform_economics/test_lab.py
pytest -q companion/ch34_operating_model_economics/tests/test_t34.py
pytest -q tests/test_ch02_econ.py
pytest -q tests/test_ch08_global_ops.py
pytest -q tests/test_ch34_operating_model.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
