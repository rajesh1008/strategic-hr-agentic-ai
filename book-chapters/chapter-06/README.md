# Chapter 6: Job Architecture, Job Evaluation and Occupational Classification

**Part II: Functional HR Mastery**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch12_data_readiness/`](../../chapters/ch12_data_readiness)
  - [`chapters/ch12_data_readiness/access.py`](../../chapters/ch12_data_readiness/access.py)
  - [`chapters/ch12_data_readiness/job_map.py`](../../chapters/ch12_data_readiness/job_map.py)
  - [`chapters/ch12_data_readiness/lineage.py`](../../chapters/ch12_data_readiness/lineage.py)
  - [`chapters/ch12_data_readiness/make_data.py`](../../chapters/ch12_data_readiness/make_data.py)
  - [`chapters/ch12_data_readiness/paste_model.py`](../../chapters/ch12_data_readiness/paste_model.py)
  - [`chapters/ch12_data_readiness/paste_rule.py`](../../chapters/ch12_data_readiness/paste_rule.py)
  - [`chapters/ch12_data_readiness/quality.py`](../../chapters/ch12_data_readiness/quality.py)
  - [`chapters/ch12_data_readiness/readiness.py`](../../chapters/ch12_data_readiness/readiness.py)
  - [`chapters/ch12_data_readiness/sectors.py`](../../chapters/ch12_data_readiness/sectors.py)

### CHRO Decision Case Listings

- **Folder:** [`age-of-agentic-ai/ch08_defend_this_salary/`](../../age-of-agentic-ai/ch08_defend_this_salary)
  - [`age-of-agentic-ai/ch08_defend_this_salary/01_route_a_benchmark_match.py`](../../age-of-agentic-ai/ch08_defend_this_salary/01_route_a_benchmark_match.py)
  - [`age-of-agentic-ai/ch08_defend_this_salary/02_the_red_rule_from_the_quarterly_note.py`](../../age-of-agentic-ai/ch08_defend_this_salary/02_the_red_rule_from_the_quarterly_note.py)
  - [`age-of-agentic-ai/ch08_defend_this_salary/03_the_offer_check_fund_peers_at_the_90th_or_add_an.py`](../../age-of-agentic-ai/ch08_defend_this_salary/03_the_offer_check_fund_peers_at_the_90th_or_add_an.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch12_ch27_job_skills/`](../../companion/ch12_ch27_job_skills)
  - [`companion/ch12_ch27_job_skills/jobarch.py`](../../companion/ch12_ch27_job_skills/jobarch.py)
  - [`companion/ch12_ch27_job_skills/ma_mobility.py`](../../companion/ch12_ch27_job_skills/ma_mobility.py)
  - [`companion/ch12_ch27_job_skills/run_job_skills.py`](../../companion/ch12_ch27_job_skills/run_job_skills.py)
  - [`companion/ch12_ch27_job_skills/run_ma_mobility.py`](../../companion/ch12_ch27_job_skills/run_ma_mobility.py)
  - [`companion/ch12_ch27_job_skills/skills.py`](../../companion/ch12_ch27_job_skills/skills.py)
  - [`companion/ch12_ch27_job_skills/test_job_skills.py`](../../companion/ch12_ch27_job_skills/test_job_skills.py)
  - [`companion/ch12_ch27_job_skills/test_ma_mobility.py`](../../companion/ch12_ch27_job_skills/test_ma_mobility.py)
- **Folder:** [`companion/ch12_catalogue_publish/`](../../companion/ch12_catalogue_publish)
  - [`companion/ch12_catalogue_publish/catalogue_publish.py`](../../companion/ch12_catalogue_publish/catalogue_publish.py)
  - [`companion/ch12_catalogue_publish/run_catalogue_publish.py`](../../companion/ch12_catalogue_publish/run_catalogue_publish.py)
  - [`companion/ch12_catalogue_publish/test_catalogue_publish.py`](../../companion/ch12_catalogue_publish/test_catalogue_publish.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-06/run_chapter.py --list
python book-chapters/chapter-06/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch12_ch27_job_skills/test_job_skills.py
pytest -q companion/ch12_ch27_job_skills/test_ma_mobility.py
pytest -q companion/ch12_catalogue_publish/test_catalogue_publish.py
pytest -q tests/test_ch12_data_readiness.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
