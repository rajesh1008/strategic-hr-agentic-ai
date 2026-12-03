# Chapter 21: Enterprise HR Data Platforms and Reference Architecture

**Part IV: Enterprise HR Agent Engineering**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch13_reference_arch/`](../../chapters/ch13_reference_arch)
  - [`chapters/ch13_reference_arch/controlled.py`](../../chapters/ch13_reference_arch/controlled.py)
  - [`chapters/ch13_reference_arch/fakes.py`](../../chapters/ch13_reference_arch/fakes.py)
  - [`chapters/ch13_reference_arch/integration.py`](../../chapters/ch13_reference_arch/integration.py)
  - [`chapters/ch13_reference_arch/make_data.py`](../../chapters/ch13_reference_arch/make_data.py)
  - [`chapters/ch13_reference_arch/reconstruct.py`](../../chapters/ch13_reference_arch/reconstruct.py)
  - [`chapters/ch13_reference_arch/skeleton.py`](../../chapters/ch13_reference_arch/skeleton.py)
  - [`chapters/ch13_reference_arch/sor.py`](../../chapters/ch13_reference_arch/sor.py)
  - [`chapters/ch13_reference_arch/trail.py`](../../chapters/ch13_reference_arch/trail.py)
  - [`chapters/ch13_reference_arch/trail_design.py`](../../chapters/ch13_reference_arch/trail_design.py)
  - [`chapters/ch13_reference_arch/views.py`](../../chapters/ch13_reference_arch/views.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch13_hris_contract/`](../../companion/ch13_hris_contract)
  - [`companion/ch13_hris_contract/hris_contract.py`](../../companion/ch13_hris_contract/hris_contract.py)
  - [`companion/ch13_hris_contract/protocol_sandbox.py`](../../companion/ch13_hris_contract/protocol_sandbox.py)
  - [`companion/ch13_hris_contract/run_hris.py`](../../companion/ch13_hris_contract/run_hris.py)
  - [`companion/ch13_hris_contract/test_hris_contract.py`](../../companion/ch13_hris_contract/test_hris_contract.py)
  - [`companion/ch13_hris_contract/test_protocol_sandbox.py`](../../companion/ch13_hris_contract/test_protocol_sandbox.py)
- **Folder:** [`companion/ch13_34_platform_economics/`](../../companion/ch13_34_platform_economics)
  - [`companion/ch13_34_platform_economics/lab.py`](../../companion/ch13_34_platform_economics/lab.py)
  - [`companion/ch13_34_platform_economics/test_lab.py`](../../companion/ch13_34_platform_economics/test_lab.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-21/run_chapter.py --list
python book-chapters/chapter-21/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch13_hris_contract/test_hris_contract.py
pytest -q companion/ch13_hris_contract/test_protocol_sandbox.py
pytest -q companion/ch13_34_platform_economics/test_lab.py
pytest -q tests/test_ch13_reference_arch.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
