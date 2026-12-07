# Changelog

## Workspace & Packaging Note
- The uploaded `apiic_agent.zip` (>45 MiB) exceeded the VM upload limit and was not synced to the sandbox; all updates were applied directly to the existing workspace `apiic_agent/` codebase (same codebase minus `.venv`), and packaged as `apiic_agent_updated.zip`.

## Added Files
- `data/deck/build_deck_data.py`: Extracts structured tables and slide narratives from the 48-slide KPMG deck (`APIIC - Draft_CETP_Information.pdf`) into CSVs and JSON.
- `data/deck/deck_growth_outlook.csv`: Extracted GVA and sectoral water-demand growth outlook (Slide 4).
- `data/deck/deck_demand.csv`: Extracted 2026, 2027, and 2040 BAU/Rapid water demand projections for all 5 estates (Slide 6).
- `data/deck/deck_surface_sources.csv`: Extracted surface water source availability and capacity data (Slides 10–12).
- `data/deck/deck_surface_constraints.csv`: Extracted surface water allocation GOs, lift-based constraints, and `"Information Not Available"` flags (Slides 10–12).
- `data/deck/deck_desal_assumptions.csv`: Extracted desalination CAPEX/OPEX unit assumptions (Slide 15).
- `data/deck/deck_desal_scenarios.csv`: Extracted desalination Scenarios A–D (15–100 MLD) CAPEX, OPEX, and breakeven (Slide 16).
- `data/deck/deck_reuse_types.csv`: Extracted Reuse Types A–D priority ranking, CAPEX, OPEX, net revenue, and payback (Slide 18).
- `data/deck/deck_opex_adjustment_rules.csv`: Extracted OPEX sensitivity/adjustment rules for chemical, power, and conveyance factors.
- `data/deck/deck_stp_conveyance.csv`: Extracted Municipal STP conveyance distances and capacities (Slides 19–22).
- `data/deck/deck_stp_revenue.csv`: Extracted Municipal STP reuse revenue and margin projections (Slides 19–22).
- `data/deck/deck_cetp_assumptions.csv`: Extracted CETP unit CAPEX/OPEX and recovery assumptions (Slides 24–32).
- `data/deck/deck_cetp_economics.csv`: Extracted 5-estate CETP economics at ₹72/kL and ₹96/kL tariffs (Slides 24–32).
- `data/deck/deck_cetp_finance_impact.csv`: Extracted Type C vs Type B/D financial impact comparisons (Slides 18, 24–32).
- `data/deck/deck_type4_blend.csv`: Extracted Type 4 freshwater + CETP + STP blend economics (Slide 32).
- `data/deck/deck_case_studies.csv`: Extracted Tirupur, Pali, Nagpur, and Chennai industrial reuse case studies (Slides 34–37).
- `data/deck/deck_business_models.csv`: Extracted BOOT, DBO, HAM, and SPV/VIWSCO business model structures (Slides 38–39).
- `data/deck/deck_ham_structure.csv`: Extracted HAM 40% APIIC grant / 60% SPV annuity structure (Slide 39).
- `data/deck/deck_narrative.json`: Extracted slide-by-slide narrative summaries across all 48 slides.
- `tools/__init__.py`: Package initializer for new deterministic deck tools.
- `tools/deck_tools.py`: Implements 13 deterministic tools covering deck lookup, reuse/desal/CETP/STP/HAM analysis, OPEX sensitivity, breakeven, and deck-vs-CSV reconciliation.
- `services/__init__.py`: Package initializer for source reference services.
- `services/source_refs.py`: Implements `make_ref` and `get_source_row_context` for row-level `source_refs` traceability.
- `docs/FAQ_BANK.csv`: 155 graded FAQs across 10 categories mapped to tools and expected sources.
- `docs/TOOL_GAP_ANALYSIS.md`: Documents gaps between existing 15 tools and the 13 new deck tools.
- `docs/DECK_DATA_ISSUES.md`: Logs 13 inconsistencies, typos, and `"Information Not Available"` gaps found in the 48-slide KPMG deck.
- `docs/TEST_PLAN.md`: Records unit test results (6/6), `py_compile` (28/28), and 15-FAQ `direct_fallback` verification (15/15 PASS).
- `frontend/index.html`: Standalone Task 4B UI HTML mirroring the redesigned dashboard and source drill-down side panel.
- `frontend/style.css`: Standalone Task 4B CSS strictly using Coral (`#FF6F61`), Deep Blue (`#1F4E9E`), Light Blue (`#EAF2FB`), White (`#FFFFFF`), and Dark Navy (`#0F274D`).
- `frontend/dashboard.js`: Standalone Task 4B JS with collapsed `"Show details"` / `"How this was derived"` and clickable `/source/...` side panel.

## Modified Files
- `app.py`: Added `GET /source/<dataset>/<row_id>` endpoint returning sanitized JSON row context for the source drill-down side panel (`# ADDED`).
- `agents/llm_orchestrator.py`: Added 13 new deck tools (28 total), `source_refs` on every tool output, clickable `Sources:` links, Task 3 directive wording (`Recommended action`, zero `"approve"`/`"if approved"`), and Task 3 investor suitability ranking fix (`# ADDED` / `# CHANGED`).
- `templates/base.html`: Updated shell for Task 4B UI (`# CHANGED`).
- `templates/dashboard.html`: Added Source Drill-Down Side Panel (`#source-drawer`) and updated header controls (`# CHANGED` / `# ADDED`).
- `static/css/style.css`: Applied strict Coral/Deep Blue/Light Blue/White/Dark Navy palette and source drawer styles (`# CHANGED`).
- `static/js/dashboard.js`: Added `"Show details"` and `"How this was derived"` collapsed-by-default toggles and clickable `/source/<dataset>/<row_id>` side-panel logic (`# CHANGED` / `# ADDED`).
