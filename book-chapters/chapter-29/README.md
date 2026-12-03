# Chapter 29: Enterprise Programme Delivery, Resilience, Cold-Start Recovery and Flagship Capstone

**Part V: Governance, Operations and Enterprise Implementation**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch35_program/`](../../chapters/ch35_program)
  - [`chapters/ch35_program/band_sprint.py`](../../chapters/ch35_program/band_sprint.py)
  - [`chapters/ch35_program/handover.py`](../../chapters/ch35_program/handover.py)
  - [`chapters/ch35_program/portfolio.py`](../../chapters/ch35_program/portfolio.py)
  - [`chapters/ch35_program/rda.py`](../../chapters/ch35_program/rda.py)
  - [`chapters/ch35_program/rollout.py`](../../chapters/ch35_program/rollout.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch35_coordinated_recovery/`](../../companion/ch35_coordinated_recovery)
  - [`companion/ch35_coordinated_recovery/cold_worker.py`](../../companion/ch35_coordinated_recovery/cold_worker.py)
  - [`companion/ch35_coordinated_recovery/integrated_recovery.py`](../../companion/ch35_coordinated_recovery/integrated_recovery.py)
  - [`companion/ch35_coordinated_recovery/recovery.py`](../../companion/ch35_coordinated_recovery/recovery.py)
  - [`companion/ch35_coordinated_recovery/test_integrated_recovery.py`](../../companion/ch35_coordinated_recovery/test_integrated_recovery.py)
  - [`companion/ch35_coordinated_recovery/test_recovery.py`](../../companion/ch35_coordinated_recovery/test_recovery.py)
- **Folder:** [`companion/ch35_flagship6/`](../../companion/ch35_flagship6)
  - [`companion/ch35_flagship6/capstone.py`](../../companion/ch35_flagship6/capstone.py)
  - [`companion/ch35_flagship6/test_capstone.py`](../../companion/ch35_flagship6/test_capstone.py)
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
- **Folder:** [`companion/ch35_release_lab/`](../../companion/ch35_release_lab)
  - [`companion/ch35_release_lab/ci_local.py`](../../companion/ch35_release_lab/ci_local.py)
  - [`companion/ch35_release_lab/release_lab.py`](../../companion/ch35_release_lab/release_lab.py)
  - [`companion/ch35_release_lab/run_lab.py`](../../companion/ch35_release_lab/run_lab.py)
  - [`companion/ch35_release_lab/test_release_lab.py`](../../companion/ch35_release_lab/test_release_lab.py)
  - [`companion/ch35_release_lab/worker.py`](../../companion/ch35_release_lab/worker.py)
- **Folder:** [`companion/ch35_delivery_fence/`](../../companion/ch35_delivery_fence)
  - [`companion/ch35_delivery_fence/fence.py`](../../companion/ch35_delivery_fence/fence.py)
  - [`companion/ch35_delivery_fence/test_fence.py`](../../companion/ch35_delivery_fence/test_fence.py)
- **Folder:** [`companion/ch35_recipient_fence/`](../../companion/ch35_recipient_fence)
  - [`companion/ch35_recipient_fence/recipient.py`](../../companion/ch35_recipient_fence/recipient.py)
  - [`companion/ch35_recipient_fence/test_recipient.py`](../../companion/ch35_recipient_fence/test_recipient.py)
- **Folder:** [`companion/ch35_aims_assurance/`](../../companion/ch35_aims_assurance)
  - [`companion/ch35_aims_assurance/aims_assurance.py`](../../companion/ch35_aims_assurance/aims_assurance.py)
  - [`companion/ch35_aims_assurance/test_aims_assurance.py`](../../companion/ch35_aims_assurance/test_aims_assurance.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-29/run_chapter.py --list
python book-chapters/chapter-29/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch35_coordinated_recovery/test_integrated_recovery.py
pytest -q companion/ch35_coordinated_recovery/test_recovery.py
pytest -q companion/ch35_flagship6/test_capstone.py
pytest -q companion/ch35_programme_resilience/tests/test_t35.py
pytest -q companion/ch35_release_lab/test_release_lab.py
pytest -q companion/ch35_delivery_fence/test_fence.py
pytest -q companion/ch35_recipient_fence/test_recipient.py
pytest -q companion/ch35_aims_assurance/test_aims_assurance.py
pytest -q tests/test_ch35_program.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
