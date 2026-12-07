# APIIC Decision Support Agent — Test Plan & Verification Results

## 1. Automated Unit & Reference Tests
- Command: `python3 -m unittest discover -s tests -v`
- Result: **6/6 PASSED** (`0.297s`)
  - `test_haversine_fallback`: PASS
  - `test_interoperable_agents`: PASS
  - `test_reference_pipeline_2027_bau`: PASS
  - `test_scenario_ranking_and_whatif`: PASS
  - `test_validation_catches_seeded_errors`: PASS
  - `test_worked_checks_section_5`: PASS

## 2. Syntax & Import Compilation Check
- Command: `python3 -m py_compile` across all `.py` files in the project
- Result: **28/28 Python files compiled with exit code 0**

## 3. End-to-End 15-FAQ `direct_fallback` Verification
All 15 representative FAQs from `docs/FAQ_BANK.csv` were executed via `LLMOrchestrator().ask(question, direct_mode=True)`. Every response was checked for:
1. Zero uncaught exceptions and non-empty output
2. Zero occurrences of `"approve"`, `"if approved"`, or `"pending approval"` (Task 3 directive tone)
3. Presence of `"Recommended action"` on analytical queries
4. 100% resolution of every `/source/<dataset>/<row_id>` link via `services.source_refs.get_source_row_context`
5. Task 3 investor suitability check (8 MLD, 50 acres): no estate with a water gap labelled `"sufficient"`

| Test ID | Category | Query Summary | Mode | Source Links | Broken Links | Banned Words | Status |
|---|---|---|---|---:|---:|---:|---|
| T01 | Simple Lookup | Naidupeta 2040 BAU & Rapid demand in KPMG deck | `offline_deterministic` | 12 | 0 | 0 | PASS |
| T02 | Simple Lookup | 4 reuse types (Type A–D) and priority order | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T03 | Comparison | Naidupeta 2040 CETP+STP reuse vs desalination at ₹80/kL | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T04 | Calculation | Desalination CAPEX & OPEX for 25 MLD, 20 km | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T05 | Calculation | Breakeven payback for ₹500 Cr CAPEX, ₹25 Cr/yr OPEX, 25 MLD @ ₹100/kL | `offline_deterministic` | 12 | 0 | 0 | PASS |
| T06 | What-If | Type C CETP OPEX with +20% power and +10% chemical cost | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T07 | Investor Match | Investor suitability for 8 MLD water and 50 acres land | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T08 | Policy / HAM | HAM 40%/60% structure in KPMG deck | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T09 | Case Studies | Chennai and Nagpur industrial reuse case studies | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T10 | Surface Constraints | Kopparthy and Orvakal surface water constraints/allocations | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T11 | Reconciliation | Reconcile KPMG deck 2027 demand vs live CSV dataset | `offline_deterministic` | 8 | 0 | 0 | PASS |
| T12 | Corporation Plan | 2027 BAU water source plan for all 5 estates | `offline_deterministic` | 12 | 0 | 0 | PASS |
| T13 | Data Quality | Validate datasets and show Data Quality Report | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T14 | Typo / Colloquial | Naidupeta reuse vs desal options and breakeven | `offline_deterministic` | 16 | 0 | 0 | PASS |
| T15 | Out-of-Scope | Capital of France (scope guard check) | `scope_guard` | 0 | 0 | 0 | PASS |

**Overall Result: 15/15 PASSED**
