# Chapter 26: Accessible Voice, Interviews and Multimodal HR Agents

**Part IV: Enterprise HR Agent Engineering**  
*The Strategic HR and Agentic AI Handbook: Definitive Expanded Edition*  
Authors: **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**

## Code & Laboratory Modules for This Chapter

### Core Chapter Modules

- **Folder:** [`chapters/ch25_interviews/`](../../chapters/ch25_interviews)
  - [`chapters/ch25_interviews/inference.py`](../../chapters/ch25_interviews/inference.py)
  - [`chapters/ch25_interviews/kit.py`](../../chapters/ch25_interviews/kit.py)
  - [`chapters/ch25_interviews/line_rows.py`](../../chapters/ch25_interviews/line_rows.py)
  - [`chapters/ch25_interviews/notes.py`](../../chapters/ch25_interviews/notes.py)
  - [`chapters/ch25_interviews/pack.py`](../../chapters/ch25_interviews/pack.py)
  - [`chapters/ch25_interviews/sectors.py`](../../chapters/ch25_interviews/sectors.py)
  - [`chapters/ch25_interviews/traits.py`](../../chapters/ch25_interviews/traits.py)
  - [`chapters/ch25_interviews/transcripts.py`](../../chapters/ch25_interviews/transcripts.py)
  - [`chapters/ch25_interviews/validity.py`](../../chapters/ch25_interviews/validity.py)
  - [`chapters/ch25_interviews/words.py`](../../chapters/ch25_interviews/words.py)

### Expanded Companion Laboratories

- **Folder:** [`companion/ch25_26_accessible_media/`](../../companion/ch25_26_accessible_media)
  - [`companion/ch25_26_accessible_media/media_gate.py`](../../companion/ch25_26_accessible_media/media_gate.py)
  - [`companion/ch25_26_accessible_media/negation_guard_eval.py`](../../companion/ch25_26_accessible_media/negation_guard_eval.py)
  - [`companion/ch25_26_accessible_media/test_accessible_media.py`](../../companion/ch25_26_accessible_media/test_accessible_media.py)
  - [`companion/ch25_26_accessible_media/test_negation_guard_eval.py`](../../companion/ch25_26_accessible_media/test_negation_guard_eval.py)

## Quick Run

Run from the repository root:

```bash
python book-chapters/chapter-26/run_chapter.py --list
python book-chapters/chapter-26/run_chapter.py
```

### Direct `pytest` Commands

```bash
pytest -q companion/ch25_26_accessible_media/test_accessible_media.py
pytest -q companion/ch25_26_accessible_media/test_negation_guard_eval.py
pytest -q tests/test_ch25_interviews.py
```

## Safety & Synthetic Fixture Notice

All organisations, employees, identifiers, keys and datasets in this chapter’s code are **synthetic local fixtures** (`production_authorised = False`). Nothing here constitutes legal advice or a production security approval.
