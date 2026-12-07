# Tool Gap Analysis & New Deck/Source Tools

## Existing Coverage
The baseline agent has **15 deterministic tools** covering live CSV calculations (`run_water_source_pipeline`, `run_whatif_analysis`, `run_data_validation`, `run_investor_facilitation`, `run_revenue_agent`, `run_project_monitoring_agent`, `get_district_water_summary`, `list_water_sources`, `list_estates`, `get_demand_summary`, `get_route_details`, `get_policy_tariffs_and_benchmarks`, `list_alternative_scenarios`, `list_land_bank_and_investors`, `get_framework_registry`).

Across the **155 FAQs** in `docs/FAQ_BANK.csv`, the existing tools had **None** or **Partial** coverage for:
- Slide-level KPMG deck queries (desalination Scenarios A–D, Type A–D reuse comparison, Type 1–4 financial tables, CETP ₹7.5 Cr/MLD & ₹1.59 Cr/yr assumptions, HAM 40/60 structure, SPV models, Tirupur/Pali/Nagpur/Chennai/Gujarat case studies, G.O.Ms.No.57 / GNSS / SPVB lift constraints).
- Explicit deck-vs-CSV reconciliation (168 vs 168.6 MLD, Slide 12 `"Information Not Available"` vs `sources.csv`).
- Standalone OPEX adjustment & breakeven calculators and clickable row-level `source_refs` drill-down.

## 13 New Tools Added (`tools/deck_tools.py`)

| # | Tool Name | Purpose | Dataset / Table Read | FAQs Unlocked |
|---|---|---|---|---|
| 1 | `get_deck_knowledge` | Search KPMG deck narrative & tables by topic, slide number, or estate | `deck_narrative.json`, `data/deck/*.csv` | Qualitative, policy, growth, and slide-specific FAQs |
| 2 | `get_reuse_model_comparison` | Compare Reuse Types A–D (CAPEX, OPEX, net revenue, break-even, tariff, priority) | `deck_reuse_types.csv`, `deck_type4_blend.csv` | Type A vs C, Type B vs D comparisons |
| 3 | `get_desalination_scenarios` | Return Desalination Scenarios A–D (15/25/50/100 MLD) and unit assumptions | `deck_desal_scenarios.csv`, `deck_desal_assumptions.csv` | Desalination viability & cluster FAQs |
| 4 | `get_stp_conveyance_plan` | Return Type 1 STP conveyance distances, elevations, CAPEX, OPEX, and revenue | `deck_stp_conveyance.csv`, `deck_stp_revenue.csv` | STP route & revenue gain FAQs |
| 5 | `get_cetp_economics` | Return CETP unit assumptions, Type B/C estate economics, and 100% TWW impact | `deck_cetp_assumptions.csv`, `deck_cetp_economics.csv`, `deck_cetp_finance_impact.csv` | CETP CAPEX, margin, and TWW offtake FAQs |
| 6 | `get_business_models` | Return the 5 SPV/PPP business models and HAM 40/60 concession structure | `deck_business_models.csv`, `deck_ham_structure.csv` | HAM, DBFOT, SPV, Anchor model FAQs |
| 7 | `get_case_studies` | Return Tirupur, Pali, Nagpur, Chennai, and Gujarat case study benchmarks | `deck_case_studies.csv` | Indian reuse & ZLD benchmark FAQs |
| 8 | `get_surface_water_constraints` | Return regional surface sources, VIWSCO, G.O.Ms.No.57, GNSS, and SPVB constraints | `deck_surface_sources.csv`, `deck_surface_constraints.csv` | Surface source & policy risk FAQs |
| 9 | `get_deck_demand_projection` | Return Slide 6 demand & deficit (2026, 2027, 2040 BAU/Rapid) + Slide 4 GVA | `deck_demand.csv`, `deck_growth_outlook.csv` | Deck demand & 2040 deficit FAQs |
| 10 | `calculate_opex_with_adjustments` | Deterministic OPEX calculator applying Slide 20 / `parameters.yaml` distance & elevation factors | `deck_opex_adjustment_rules.csv`, `config/parameters.yaml` | Custom OPEX sensitivity calculations |
| 11 | `calculate_breakeven` | Deterministic simple/discounted payback & annual margin calculator | `config/parameters.yaml` | Custom CAPEX/OPEX/tariff breakeven FAQs |
| 12 | `reconcile_deck_vs_csv` | Compare deck tables vs live CSVs and list exact discrepancies | `deck_demand.csv`, `demand.csv`, `deck_surface_sources.csv`, `sources.csv`, `deck_desal_scenarios.csv`, `alternative_scenarios.csv` | Deck-vs-CSV reconciliation FAQs |
| 13 | `get_source_ref` | Look up exact row + neighbouring rows by `dataset` and `row_id` | Any CSV in `data/` or `data/deck/` | Clickable source drill-down |
