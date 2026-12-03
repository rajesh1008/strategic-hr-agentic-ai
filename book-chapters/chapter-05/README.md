# Chapter 5: Workforce Planning, Labour-Market Intelligence and Capacity

**Part II: Functional HR Mastery**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch31_restructuring/`](../../chapters/ch31_restructuring)
  - [`chapters/ch31_restructuring/exposure.py`](../../chapters/ch31_restructuring/exposure.py)
  - [`chapters/ch31_restructuring/model.py`](../../chapters/ch31_restructuring/model.py)
  - [`chapters/ch31_restructuring/scenario_agent.py`](../../chapters/ch31_restructuring/scenario_agent.py)
  - [`chapters/ch31_restructuring/scenarios.py`](../../chapters/ch31_restructuring/scenarios.py)
  - [`chapters/ch31_restructuring/sectors.py`](../../chapters/ch31_restructuring/sectors.py)
  - [`chapters/ch31_restructuring/selection.py`](../../chapters/ch31_restructuring/selection.py)
  - [`chapters/ch31_restructuring/timeline.py`](../../chapters/ch31_restructuring/timeline.py)

### CHRO Decision Case Listings

- **Folder:** [`age-of-agentic-ai/ch04_seats_and_people/`](../../age-of-agentic-ai/ch04_seats_and_people)
  - [`age-of-agentic-ai/ch04_seats_and_people/01_clean_the_id_before_any_model.py`](../../age-of-agentic-ai/ch04_seats_and_people/01_clean_the_id_before_any_model.py)
  - [`age-of-agentic-ai/ch04_seats_and_people/02_weighted_linkage_three_routes.py`](../../age-of-agentic-ai/ch04_seats_and_people/02_weighted_linkage_three_routes.py)
  - [`age-of-agentic-ai/ch04_seats_and_people/03_widening_raw_intervals_to_their_stated_coverage.py`](../../age-of-agentic-ai/ch04_seats_and_people/03_widening_raw_intervals_to_their_stated_coverage.py)
  - [`age-of-agentic-ai/ch04_seats_and_people/04_the_reason_the_cfo_cares_about_goes_to_a_person.py`](../../age-of-agentic-ai/ch04_seats_and_people/04_the_reason_the_cfo_cares_about_goes_to_a_person.py)
  - [`age-of-agentic-ai/ch04_seats_and_people/05_the_sourcing_model.py`](../../age-of-agentic-ai/ch04_seats_and_people/05_the_sourcing_model.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch31_wfp/`](../../companion/ch31_wfp)
  - [`companion/ch31_wfp/allocate.py`](../../companion/ch31_wfp/allocate.py)
  - [`companion/ch31_wfp/controls.py`](../../companion/ch31_wfp/controls.py)
  - [`companion/ch31_wfp/demand.py`](../../companion/ch31_wfp/demand.py)
  - [`companion/ch31_wfp/diagrams/wfp_diagrams.py`](../../companion/ch31_wfp/diagrams/wfp_diagrams.py)
  - [`companion/ch31_wfp/fan.py`](../../companion/ch31_wfp/fan.py)
  - [`companion/ch31_wfp/markov.py`](../../companion/ch31_wfp/markov.py)
  - [`companion/ch31_wfp/run_wfp.py`](../../companion/ch31_wfp/run_wfp.py)
  - [`companion/ch31_wfp/skills_bbba.py`](../../companion/ch31_wfp/skills_bbba.py)
  - [`companion/ch31_wfp/survival.py`](../../companion/ch31_wfp/survival.py)
  - [`companion/ch31_wfp/tests/test_wfp.py`](../../companion/ch31_wfp/tests/test_wfp.py)
  - [`companion/ch31_wfp/wfp_data.py`](../../companion/ch31_wfp/wfp_data.py)
- **Folder:** [`companion/ch31_33_flagship3/`](../../companion/ch31_33_flagship3)
  - [`companion/ch31_33_flagship3/test_workforce.py`](../../companion/ch31_33_flagship3/test_workforce.py)
  - [`companion/ch31_33_flagship3/workforce.py`](../../companion/ch31_33_flagship3/workforce.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-05/run_chapter.py --list
python book-chapters/chapter-05/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch31_wfp/tests/test_wfp.py
pytest -q companion/ch31_33_flagship3/test_workforce.py
pytest -q tests/test_ch31_restructuring.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
