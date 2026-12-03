# Chapter 24: Governed Retrieval, Model Gateways and Source Provenance

**Part IV: Enterprise HR Agent Engineering**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch17_surface_brain/`](../../chapters/ch17_surface_brain)
  - [`chapters/ch17_surface_brain/assistant.py`](../../chapters/ch17_surface_brain/assistant.py)
  - [`chapters/ch17_surface_brain/cost.py`](../../chapters/ch17_surface_brain/cost.py)
  - [`chapters/ch17_surface_brain/drive_scan.py`](../../chapters/ch17_surface_brain/drive_scan.py)
  - [`chapters/ch17_surface_brain/entitled.py`](../../chapters/ch17_surface_brain/entitled.py)
  - [`chapters/ch17_surface_brain/evalsuite.py`](../../chapters/ch17_surface_brain/evalsuite.py)
  - [`chapters/ch17_surface_brain/gateway.py`](../../chapters/ch17_surface_brain/gateway.py)
  - [`chapters/ch17_surface_brain/incident.py`](../../chapters/ch17_surface_brain/incident.py)
  - [`chapters/ch17_surface_brain/pilot_log.py`](../../chapters/ch17_surface_brain/pilot_log.py)
  - [`chapters/ch17_surface_brain/pilot_replay.py`](../../chapters/ch17_surface_brain/pilot_replay.py)
  - [`chapters/ch17_surface_brain/retrieve.py`](../../chapters/ch17_surface_brain/retrieve.py)
  - [`chapters/ch17_surface_brain/surfaces.py`](../../chapters/ch17_surface_brain/surfaces.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch17_grounded_retrieval/`](../../companion/ch17_grounded_retrieval)
  - [`companion/ch17_grounded_retrieval/hr_agentops.py`](../../companion/ch17_grounded_retrieval/hr_agentops.py)
  - [`companion/ch17_grounded_retrieval/hr_retrieval.py`](../../companion/ch17_grounded_retrieval/hr_retrieval.py)
  - [`companion/ch17_grounded_retrieval/run_lab.py`](../../companion/ch17_grounded_retrieval/run_lab.py)
  - [`companion/ch17_grounded_retrieval/test_hr_agentops.py`](../../companion/ch17_grounded_retrieval/test_hr_agentops.py)
  - [`companion/ch17_grounded_retrieval/test_hr_retrieval.py`](../../companion/ch17_grounded_retrieval/test_hr_retrieval.py)
- **Folder:** [`companion/ch17_signed_provenance/`](../../companion/ch17_signed_provenance)
  - [`companion/ch17_signed_provenance/signed_policy.py`](../../companion/ch17_signed_provenance/signed_policy.py)
  - [`companion/ch17_signed_provenance/test_signed_policy.py`](../../companion/ch17_signed_provenance/test_signed_policy.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-24/run_chapter.py --list
python book-chapters/chapter-24/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch17_grounded_retrieval/test_hr_agentops.py
pytest -q companion/ch17_grounded_retrieval/test_hr_retrieval.py
pytest -q companion/ch17_signed_provenance/test_signed_policy.py
pytest -q tests/test_ch17_surface_brain.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
