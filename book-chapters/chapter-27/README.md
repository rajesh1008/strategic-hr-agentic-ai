# Chapter 27: Privacy, AI Governance, Employment Law and Bias Audits

**Part V: Governance, Operations and Enterprise Implementation**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch06_high_risk/`](../../chapters/ch06_high_risk)
  - [`chapters/ch06_high_risk/checker.py`](../../chapters/ch06_high_risk/checker.py)
  - [`chapters/ch06_high_risk/councils.py`](../../chapters/ch06_high_risk/councils.py)
  - [`chapters/ch06_high_risk/intake.py`](../../chapters/ch06_high_risk/intake.py)

### CHRO Decision Case Listings

- **Folder:** [`age-of-agentic-ai/ch14_the_audit/`](../../age-of-agentic-ai/ch14_the_audit)
  - [`age-of-agentic-ai/ch14_the_audit/01_floors_in_code_duties_to_a_person.py`](../../age-of-agentic-ai/ch14_the_audit/01_floors_in_code_duties_to_a_person.py)
  - [`age-of-agentic-ai/ch14_the_audit/02_what_gap_could_this_audit_have_found.py`](../../age-of-agentic-ai/ch14_the_audit/02_what_gap_could_this_audit_have_found.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch06_dpdp_retention/`](../../companion/ch06_dpdp_retention)
  - [`companion/ch06_dpdp_retention/multi_layer_erasure.py`](../../companion/ch06_dpdp_retention/multi_layer_erasure.py)
  - [`companion/ch06_dpdp_retention/retention.py`](../../companion/ch06_dpdp_retention/retention.py)
  - [`companion/ch06_dpdp_retention/run_lab.py`](../../companion/ch06_dpdp_retention/run_lab.py)
  - [`companion/ch06_dpdp_retention/test_multi_layer_erasure.py`](../../companion/ch06_dpdp_retention/test_multi_layer_erasure.py)
  - [`companion/ch06_dpdp_retention/test_retention.py`](../../companion/ch06_dpdp_retention/test_retention.py)
- **Folder:** [`companion/ch35_aims_assurance/`](../../companion/ch35_aims_assurance)
  - [`companion/ch35_aims_assurance/aims_assurance.py`](../../companion/ch35_aims_assurance/aims_assurance.py)
  - [`companion/ch35_aims_assurance/test_aims_assurance.py`](../../companion/ch35_aims_assurance/test_aims_assurance.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-27/run_chapter.py --list
python book-chapters/chapter-27/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch06_dpdp_retention/test_multi_layer_erasure.py
pytest -q companion/ch06_dpdp_retention/test_retention.py
pytest -q companion/ch35_aims_assurance/test_aims_assurance.py
pytest -q tests/test_ch06_high_risk.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
