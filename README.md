# APIIC Integrated Decision Support Framework (Prototype)

An AI-enabled Integrated Decision Support Framework prototype for the **Andhra Pradesh Industrial Infrastructure Corporation (APIIC)**, demonstrating *"define a method once and reuse it across services, changing only the service-specific inputs."*

> **Disclaimer:** Decision-support output only. Approval rests with authorised APIIC officials. All datasets generated and used in this prototype are **MOCK/ILLUSTRATIVE**.

## Architecture
1. **Common Pillars** (`config/agents_registry.yaml`): Business Development, Revenue Augmentation, Cost Optimization, Financial Modelling and Planning, Operational Efficiency, Performance Monitoring.
2. **Standard Model Library** (`models/`): 9 deterministic, versioned, unit-tested Python modules parameterized via `config/parameters.yaml` and `config/weights.yaml`.
3. **Agent & Orchestration Layer** (`agents/`):
   - **Water Source and Infrastructure Planning Agent** (Full 6-step pilot)
   - **Revenue Management Agent** & **Infrastructure Project Monitoring Agent** (Model reuse demos)
   - **Investor Facilitation Agent** (Cross-agent interoperability with Land Bank + live Water Source Agent + Role-Based Access Control)
   - **LLM Orchestrator** (`agents/llm_orchestrator.py`): OpenAI `gpt-4o-mini` tool-calling loop with numeric grounding verification and a deterministic **no-LLM direct mode** fallback.

## Setup & Run Instructions
```bash
python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Add your OPENAI_API_KEY (optional if using Direct Mode / CLI)
python data/generate_mock_data.py
```

### 1. Run Unit Tests & Reference Test Case (Section 5)
```bash
pytest -v
# or without pytest:
python -m unittest discover -s tests -v
```

### 2. Run No-LLM CLI Fallback
```bash
python run_pipeline.py --year 2027 --scenario BAU
# With what-if tariff sensitivity and investor query:
python run_pipeline.py --year 2027 --scenario BAU --reuse-tariff 80 --investor-mld 8 --investor-acres 50
```

### 3. Start the Flask Central MIS Dashboard
```bash
python app.py
# Open http://127.0.0.1:5000
```

## Key Assumptions (MOCK/ILLUSTRATIVE)
- **Base OPEX per MLD:** Tuned within ₹0.70–0.80 Cr/MLD/yr by pipe size/route in `routes.csv` (e.g., ₹0.80 Cr/MLD/yr for major reservoir trunk mains; ₹0.70 Cr/MLD/yr for secondary STP reuse lines) to reproduce the Section 5 reference OPEX of ₹148.9 Cr/yr.
- **Scenario Scoring Weights:** Default equal weights (`1.0` each, normalized to `1/6`) across the 6 criteria in `config/weights.yaml`.
- **Filler Estates:** 6 additional estates (`Atchutapuram SEZ`, `Menakur`, `Pydibhimavaram`, `Donakonda`, `Mallavalli`, `Kakinada SEZ`) seeded for scale testing, including 4 deliberate data quality errors (`estates.csv` missing longitude, `demand.csv` negative demand, `sources.csv` zero availability, `tariffs.csv` ₹600/kL typo).
