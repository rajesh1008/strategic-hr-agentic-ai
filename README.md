# The Strategic HR and Agentic AI Handbook: companion code

Runnable examples, synthetic fixtures, recorded model runs and evaluation harnesses for
**The Strategic HR and Agentic AI Handbook** by Rajesh Ranjan Mahapatra and Abhishek Agrawal.

Every code listing in the book comes from a file in this repository, and every model output the book
quotes comes from a recorded run in `runs/`. If the book shows it, you can read it here or run it yourself.

> **All organizations and people here are synthetic.** Hartwell Infrastructure & Services, Ashby & Lowe,
> Quayfen Outsourcing and every other company, employee, applicant, email address and phone number are
> invented for the book. No real person's data appears in any fixture or run. Nothing here is legal advice.

## Definitive Expanded Edition (30 Chapters): Chapter-by-Chapter Code Index

Co-authored by **Rajesh Ranjan Mahapatra** and **Abhishek Agrawal**.
Every chapter of the 30-chapter Definitive Expanded Edition (EPUB, Self-Contained HTML and A5 Visual Edition) has a dedicated folder under [`book-chapters/`](book-chapters/) linking its core modules, CHRO decision cases and expanded synthetic companion laboratories (`companion/`, **44 disjoint test suites / 1,285 verified tests**).

Run the complete 44-suite expanded companion verification baseline:

```bash
pip install -r requirements-companion.txt
python scripts/run_companion_inventory.py
```

| Ch | Part | Chapter Title | Chapter Code Folder | Expanded Companion Labs |
|---:|---|---|---|---|
| 01 | Part I | Strategic HR in the Age of Agentic AI | [`book-chapters/chapter-01/`](book-chapters/chapter-01/) | Core `chapters/` & decision listings |
| 02 | Part I | The CHRO’s AI Decision Framework | [`book-chapters/chapter-02/`](book-chapters/chapter-02/) | Core `chapters/` & decision listings |
| 03 | Part I | HR Operating Models, Economics and Transformation Strategy | [`book-chapters/chapter-03/`](book-chapters/chapter-03/) | `ch08_24_service_roster`, `ch13_34_platform_economics`, `ch34_operating_model_economics` |
| 04 | Part I | Discovering, Prioritising and Measuring AI Value | [`book-chapters/chapter-04/`](book-chapters/chapter-04/) | Core `chapters/` & decision listings |
| 05 | Part II | Workforce Planning, Labour-Market Intelligence and Capacity | [`book-chapters/chapter-05/`](book-chapters/chapter-05/) | `ch31_wfp`, `ch31_33_flagship3` |
| 06 | Part II | Job Architecture, Job Evaluation and Occupational Classification | [`book-chapters/chapter-06/`](book-chapters/chapter-06/) | `ch12_ch27_job_skills`, `ch12_catalogue_publish` |
| 07 | Part II | Enterprise Skills Intelligence and Knowledge Architecture | [`book-chapters/chapter-07/`](book-chapters/chapter-07/) | `ch12_ch27_flagship2`, `ch27_31_inclusion_market` |
| 08 | Part II | Talent Acquisition, Assessment and Internal Mobility | [`book-chapters/chapter-08/`](book-chapters/chapter-08/) | `ch08_24_service_roster` |
| 09 | Part II | Performance, Succession, Leadership and Learning | [`book-chapters/chapter-09/`](book-chapters/chapter-09/) | `ch33_manager_work`, `ch31_33_flagship3` |
| 10 | Part II | Enterprise Compensation Strategy, Pay Equity and Benefits | [`book-chapters/chapter-10/`](book-chapters/chapter-10/) | `ch29_comp_cycle` |
| 11 | Part II | Compensation Cycles, Incentives and Payroll Operations | [`book-chapters/chapter-11/`](book-chapters/chapter-11/) | `ch29_comp_cycle`, `ch29_india_reconcile`, `ch29_remittance_gate` |
| 12 | Part II | Employment Classification, Discrimination Law and Global Compliance | [`book-chapters/chapter-12/`](book-chapters/chapter-12/) | `ch29_compliance_rules`, `ch32_status` |
| 13 | Part II | India HR, Global Operations and Regional Labour Regimes | [`book-chapters/chapter-13/`](book-chapters/chapter-13/) | `ch29_india_reconcile`, `ch29_compliance_rules` |
| 14 | Part II | Employee Experience, HR Services and Organisational Culture | [`book-chapters/chapter-14/`](book-chapters/chapter-14/) | `ch26_28_32_ex` |
| 15 | Part II | Employee Relations, Investigations, Safety and Responsible Workforce Design | [`book-chapters/chapter-15/`](book-chapters/chapter-15/) | `ch26_28_32_ex` |
| 16 | Part II | Organisation Design, Contingent Work, Global Mobility and Worker Voice | [`book-chapters/chapter-16/`](book-chapters/chapter-16/) | `ch32_status`, `ch26_28_32_ex` |
| 17 | Part III | People Analytics, Causal Inference, Uplift and Decision Science | [`book-chapters/chapter-17/`](book-chapters/chapter-17/) | `ch28_31_quant_lab`, `ch28_31_causal_measurement` |
| 18 | Part III | Evaluation Engineering: From Unit Checks to Business Outcomes | [`book-chapters/chapter-18/`](book-chapters/chapter-18/) | `ch20_eval_contract` |
| 19 | Part III | Fairness Testing That Survives Scrutiny | [`book-chapters/chapter-19/`](book-chapters/chapter-19/) | `ch27_31_inclusion_market` |
| 20 | Part III | Shadow Mode, Canary Releases and the Five Delivery Gates | [`book-chapters/chapter-20/`](book-chapters/chapter-20/) | `ch35_release_lab` |
| 21 | Part IV | Enterprise HR Data Platforms and Reference Architecture | [`book-chapters/chapter-21/`](book-chapters/chapter-21/) | `ch13_hris_contract`, `ch13_34_platform_economics` |
| 22 | Part IV | Agent Fabric, Context Engineering and Policy Engines | [`book-chapters/chapter-22/`](book-chapters/chapter-22/) | `ch13_context_gate` |
| 23 | Part IV | Identity, Data Boundaries, Build-or-Buy and Enterprise Integration | [`book-chapters/chapter-23/`](book-chapters/chapter-23/) | `ch13_context_gate`, `ch13_hris_contract` |
| 24 | Part IV | Governed Retrieval, Model Gateways and Source Provenance | [`book-chapters/chapter-24/`](book-chapters/chapter-24/) | `ch17_grounded_retrieval`, `ch17_signed_provenance` |
| 25 | Part IV | Durable Workflows, Human Approval and Controlled Execution | [`book-chapters/chapter-25/`](book-chapters/chapter-25/) | `ch35_delivery_fence`, `ch35_recipient_fence` |
| 26 | Part IV | Accessible Voice, Interviews and Multimodal HR Agents | [`book-chapters/chapter-26/`](book-chapters/chapter-26/) | `ch25_26_accessible_media` |
| 27 | Part V | Privacy, AI Governance, Employment Law and Bias Audits | [`book-chapters/chapter-27/`](book-chapters/chapter-27/) | `ch06_dpdp_retention`, `ch35_aims_assurance` |
| 28 | Part V | AgentOps, Observability, Incidents and Continuous Monitoring | [`book-chapters/chapter-28/`](book-chapters/chapter-28/) | `ch35_programme_resilience` |
| 29 | Part V | Enterprise Programme Delivery, Resilience, Cold-Start Recovery and Flagship Capstone | [`book-chapters/chapter-29/`](book-chapters/chapter-29/) | `ch35_coordinated_recovery`, `ch35_flagship6`, `ch35_programme_resilience`, `ch35_release_lab`, `ch35_delivery_fence`, `ch35_recipient_fence`, `ch35_aims_assurance` |
| 30 | Part V | Executive Assurance, Human-Capital Reporting and the Six-Month Board Plan | [`book-chapters/chapter-30/`](book-chapters/chapter-30/) | `ch36_board_story` |

## What's in the repository

| Path | What it holds |
|---|---|
| `hrai/` | Shared library: `llm.py` (the only model client, with run capture), `gate.py` (policy gate), `trail.py` (audit log) |
| `hartwell_gate/policies/` | Hartwell Gate policies as YAML, versioned |
| `fixtures/` | Synthetic data: `hartwell/` and one folder per sector organization (`fixtures/README.md`, `MANIFEST.json`) |
| `chapters/chNN_slug/` | The examples for one chapter (ch00 to ch36); each module docstring names the book section it belongs to |
| `runs/chNN/<example>/` | Recorded runs, one JSON per run: request, response, model, usage and the git commit that produced it |
| `tests/` | Offline unit tests (no key, no network); tests marked `live` call the real API |

## Also here: *Strategic HR in the Age of Agentic AI*

The folder [`age-of-agentic-ai/`](age-of-agentic-ai/) holds the code listings for the companion book
**Strategic HR in the Age of Agentic AI: Decisions, Evidence and Value for the CHRO** by Rajesh Ranjan
Mahapatra and Abhishek Agrawal: 48 listings across 15 chapters, indexed by chapter in
[`age-of-agentic-ai/README.md`](age-of-agentic-ai/README.md). They are standalone files and do not use
the `hrai/` library.

## Setup

Requires Python 3.11 or later.

```bash
git clone https://github.com/rajesh1008/strategic-hr-agentic-ai.git
cd strategic-hr-agentic-ai
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
```

## You don't need an API key to read the outputs

Every model call the book quotes is saved in `runs/`. Open any JSON file there to see the exact prompt,
the raw response, the model name, token usage and the commit the run came from. For example:

```bash
ls runs/ch29/explain/
python -m json.tool runs/ch29/explain/<timestamp>-claude-haiku-5-5.json | less
```

Files ending in `-no-model.json` are deterministic runs (pure code, no model call).

## Run the tests

```bash
pytest -q              # offline tests: no key, no network
pytest -q -m live      # live tests against the real API (needs ANTHROPIC_API_KEY; skipped otherwise)
```

## Run the chapter examples

Each example is a module you run from the repository root:

```bash
python -m chapters.ch00_sample.shortlist_agent   # calls the model, needs a key
python -m chapters.ch29_pay.paygap          # deterministic, no key needed
python -m chapters.ch29_pay.explain         # calls the model, needs a key
```

The module docstring at the top of each file says which book section it supports and whether it calls a
model. Deterministic examples run without a key. Running an example writes a new run record under `runs/`.

### Optional: live model runs

Examples that call a model need your own Anthropic API key in the environment:

```bash
export ANTHROPIC_API_KEY=...       # your own key; never commit it
export HRAI_MODEL=...              # optional: override the pinned model
```

You can also keep these in a local `.env` file (copy `.env.example`) and load it with
`set -a; . ./.env; set +a`. `.env` files are ignored by git. The key is read from the environment only
and is never logged, printed or stored in a run record.

Models change. A run record names the exact model and SDK that produced it, and re-running may give
different wording. The book quotes the recorded run, not a paraphrase.

## License

This repository uses two licenses:

- **Code** (Python source, tests, `pyproject.toml`): [MIT License](LICENSE).
- **Content** (fixtures, data files, Hartwell Gate policies, run records and any figures): [Creative Commons
  Attribution 4.0 International (CC BY 4.0)](LICENSE-CONTENT).

**The book itself is not licensed.** The text of *The Strategic HR and Agentic AI Handbook* remains
copyright © 2027 Rajesh Ranjan Mahapatra, all rights reserved. Neither license above grants any rights to it.

## Citation

> Rajesh Ranjan Mahapatra, *The Strategic HR and Agentic AI Handbook*, companion code,
> https://github.com/rajesh1008/strategic-hr-agentic-ai (2027).
