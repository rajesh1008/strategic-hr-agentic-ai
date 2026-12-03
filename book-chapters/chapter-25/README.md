# Chapter 25: Durable Workflows, Human Approval and Controlled Execution

**Part IV: Enterprise HR Agent Engineering**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch14_controlled_actions/`](../../chapters/ch14_controlled_actions)
  - [`chapters/ch14_controlled_actions/actions.py`](../../chapters/ch14_controlled_actions/actions.py)
  - [`chapters/ch14_controlled_actions/agent.py`](../../chapters/ch14_controlled_actions/agent.py)
  - [`chapters/ch14_controlled_actions/fakes.py`](../../chapters/ch14_controlled_actions/fakes.py)
  - [`chapters/ch14_controlled_actions/paths.py`](../../chapters/ch14_controlled_actions/paths.py)
  - [`chapters/ch14_controlled_actions/sectors.py`](../../chapters/ch14_controlled_actions/sectors.py)
- **Folder:** [`chapters/ch16_routing/`](../../chapters/ch16_routing)
  - [`chapters/ch16_routing/calibrate.py`](../../chapters/ch16_routing/calibrate.py)
  - [`chapters/ch16_routing/compare.py`](../../chapters/ch16_routing/compare.py)
  - [`chapters/ch16_routing/flags.py`](../../chapters/ch16_routing/flags.py)
  - [`chapters/ch16_routing/make_data.py`](../../chapters/ch16_routing/make_data.py)
  - [`chapters/ch16_routing/quayfen.py`](../../chapters/ch16_routing/quayfen.py)
  - [`chapters/ch16_routing/screen.py`](../../chapters/ch16_routing/screen.py)
  - [`chapters/ch16_routing/sectors.py`](../../chapters/ch16_routing/sectors.py)

### CHRO Decision Case Listings

- **Folder:** [`age-of-agentic-ai/ch13_still_checking/`](../../age-of-agentic-ai/ch13_still_checking)
  - [`age-of-agentic-ai/ch13_still_checking/01_the_stop_rule_as_a_test.py`](../../age-of-agentic-ai/ch13_still_checking/01_the_stop_rule_as_a_test.py)
  - [`age-of-agentic-ai/ch13_still_checking/02_plant_then_measure_with_an_honest_interval.py`](../../age-of-agentic-ai/ch13_still_checking/02_plant_then_measure_with_an_honest_interval.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch35_delivery_fence/`](../../companion/ch35_delivery_fence)
  - [`companion/ch35_delivery_fence/fence.py`](../../companion/ch35_delivery_fence/fence.py)
  - [`companion/ch35_delivery_fence/test_fence.py`](../../companion/ch35_delivery_fence/test_fence.py)
- **Folder:** [`companion/ch35_recipient_fence/`](../../companion/ch35_recipient_fence)
  - [`companion/ch35_recipient_fence/recipient.py`](../../companion/ch35_recipient_fence/recipient.py)
  - [`companion/ch35_recipient_fence/test_recipient.py`](../../companion/ch35_recipient_fence/test_recipient.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-25/run_chapter.py --list
python book-chapters/chapter-25/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch35_delivery_fence/test_fence.py
pytest -q companion/ch35_recipient_fence/test_recipient.py
pytest -q tests/test_ch14_controlled_actions.py
pytest -q tests/test_ch16_routing.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
