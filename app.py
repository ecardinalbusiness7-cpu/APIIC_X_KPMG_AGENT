"""
Flask Web Application & Central MIS Dashboard for APIIC Decision Support Framework.
Starts at http://127.0.0.1:5000
"""

from datetime import datetime
from pathlib import Path
import json
import math
import sys

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from flask import Flask, Response, jsonify, render_template, request, send_file, stream_with_context

def _sanitize_json(obj):
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json(v) for v in obj]
    return obj


from agents.water_source_agent import WaterSourceAgent, CORE_ESTATES
from agents.revenue_agent import RevenueAgent
from agents.project_agent import ProjectMonitoringAgent
from agents.investor_agent import InvestorFacilitationAgent
from agents.llm_orchestrator import LLMOrchestrator
from models.config_loader import OUTPUTS_DIR, load_parameters, load_agents_registry, load_weights
from models.exporters import export_excel, export_markdown_summary, export_pdf_summary
from services.source_refs import get_source_row_context  # ADDED
from services.recommendations import get_dynamic_recommendations

app = Flask(__name__, template_folder=str(ROOT_DIR / "templates"), static_folder=str(ROOT_DIR / "static"))

water_agent = WaterSourceAgent()
orchestrator = LLMOrchestrator()
RUN_STORE: dict[str, dict] = {}


def _ensure_default_run() -> tuple[str, dict]:
    if "default" not in RUN_STORE:
        res = water_agent.run(params={"year": 2027, "scenario": "BAU", "estate_ids": CORE_ESTATES})
        try:
            export_excel(res, "default")
        except Exception:
            pass
        RUN_STORE["default"] = res
    return "default", RUN_STORE["default"]


@app.route("/")
def dashboard():
    run_id, res = _ensure_default_run()
    dfs = water_agent.load_data()
    sources_list = dfs["sources"].to_dict(orient="records")
    districts = sorted({e["district"] for e in res["estate_assessments"]})
    weights = load_weights()["criteria_weights"]
    return render_template(
        "dashboard.html",
        run_id=run_id,
        res=res,
        sources=sources_list,
        districts=districts,
        weights=weights,
    )


@app.route("/working")
@app.route("/about")
def working_view():
    return render_template("working.html")


@app.route("/faqs")
def faqs_view():
    import pandas as pd
    faq_path = ROOT_DIR / "data" / "ap_water_faqs.csv"
    df = pd.read_csv(faq_path).where(pd.notna(pd.read_csv(faq_path)), "")
    faqs = df.to_dict(orient="records")
    categories = {}
    for f in faqs:
        c = f["category"]
        categories[c] = categories.get(c, 0) + 1
    return render_template("faqs.html", faqs=faqs, categories=categories)


@app.route("/api/recommendations", methods=["GET"])
def api_recommendations():
    q = request.args.get("q", "")
    mode = request.args.get("mode", "non_ai")
    res = get_dynamic_recommendations(q, mode=mode, limit=6)
    return jsonify(_sanitize_json(res))


@app.route("/estate/<estate_id>")
def estate_view(estate_id: str):
    run_id, res = _ensure_default_run()
    est = next((e for e in res["estate_assessments"] if e["estate_id"] == estate_id), None)
    if not est:
        return f"Estate {estate_id} not found", 404
    lines = [l for l in res["line_items"] if l["estate_id"] == estate_id]
    return render_template("estate.html", res=res, estate=est, lines=lines, run_id=run_id)


@app.route("/district/<name>")
def district_view(name: str):
    run_id, res = _ensure_default_run()
    estates = [e for e in res["estate_assessments"] if e["district"].lower() == name.lower()]
    if not estates:
        return f"District {name} not found", 404
    summary = {
        "district": name,
        "total_demand_MLD": round(sum(e["demand_MLD"] for e in estates), 1),
        "total_supplied_MLD": round(sum(e["total_supplied_MLD"] for e in estates), 1),
        "total_capex_Cr": round(sum(e["capex_Cr"] for e in estates), 1),
        "total_opex_Cr_yr": round(sum(e["opex_Cr_yr"] for e in estates), 1),
        "total_revenue_Cr_yr": round(sum(e["revenue_Cr_yr"] for e in estates), 2),
    }
    return render_template("district.html", res=res, estates=estates, summary=summary, run_id=run_id)


@app.route("/agents")
def agents_registry_view():
    registry = load_agents_registry()
    params = load_parameters()
    models_meta = params["model_readiness_registry"]
    rev_res = RevenueAgent().run()
    prj_res = ProjectMonitoringAgent().run()
    inv_res = InvestorFacilitationAgent().run(params={"required_water_MLD": 8.0, "required_land_acres": 50.0, "role": "senior_management"})
    return render_template(
        "registry.html",
        registry=registry,
        models_meta=models_meta,
        rev_res=rev_res,
        prj_res=prj_res,
        inv_res=inv_res,
    )


@app.route("/api/validate", methods=["POST"])
def api_validate():
    dq = water_agent.validate()
    return jsonify(dq)


@app.route("/api/run", methods=["POST"])
def api_run():
    body = request.get_json(silent=True) or {}
    year = int(body.get("year", 2027))
    scenario = str(body.get("scenario", "BAU"))
    estate_ids = body.get("estate_ids") or CORE_ESTATES
    weights_override = body.get("weights_override")

    res = water_agent.run(params={"year": year, "scenario": scenario, "estate_ids": estate_ids, "weights_override": weights_override})
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_excel(res, run_id)
    export_markdown_summary(res, run_id)
    export_pdf_summary(res, run_id)
    RUN_STORE[run_id] = res
    RUN_STORE["default"] = res
    return jsonify({"run_id": run_id, "result": res})


@app.route("/api/whatif", methods=["POST"])
def api_whatif():
    body = request.get_json(silent=True) or {}
    base_params = {
        "year": int(body.get("year", 2027)),
        "scenario": str(body.get("scenario", "BAU")),
        "estate_ids": body.get("estate_ids") or CORE_ESTATES,
    }
    overrides = body.get("overrides") or {}
    who = str(body.get("who", "MIS Official"))
    wif = water_agent.what_if(base_params, overrides, who=who)
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_excel(wif["after_full"], run_id)
    RUN_STORE[run_id] = wif["after_full"]
    return jsonify({"run_id": run_id, "whatif": wif})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    try:
        body = request.get_json(silent=True) or {}
        question = str(body.get("question", "")).strip()
        direct_mode = bool(body.get("direct_mode", False))
        if not question:
            return jsonify({"error": "Question cannot be empty."}), 400
        resp = orchestrator.ask(question, direct_mode=direct_mode)
        safe_resp = _sanitize_json(resp)
        return Response(json.dumps(safe_resp, default=str, allow_nan=False), status=200, mimetype="application/json")
    except Exception as exc:
        return jsonify({
            "error": f"LLM/Agent error: {type(exc).__name__}: {exc}",
            "mode": "error",
            "tool_calls": []
        }), 500


@app.route("/api/chat/stream", methods=["POST"])
def api_chat_stream():
    body = request.get_json(silent=True) or {}
    question = str(body.get("question", "")).strip()
    direct_mode = bool(body.get("direct_mode", False))
    if not question:
        return jsonify({"error": "Question cannot be empty."}), 400

    def generate():
        try:
            for ev in orchestrator.ask_stream(question, direct_mode=direct_mode):
                safe_ev = _sanitize_json(ev)
                yield f"data: {json.dumps(safe_ev, default=str, allow_nan=False)}\n\n"
        except Exception as exc:
            err_ev = {"type": "fatal_error", "message": f"LLM/Agent error: {type(exc).__name__}: {exc}"}
            yield f"data: {json.dumps(err_ev, default=str)}\n\n"

    return Response(
        stream_with_context(generate()),
        status=200,
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/export/<run_id>", methods=["GET"])
def api_export(run_id: str):
    xlsx_path = Path(OUTPUTS_DIR) / f"apiic_water_report_{run_id}.xlsx"
    if not xlsx_path.exists():
        return jsonify({"error": f"Report for run_id={run_id} not found"}), 404
    return send_file(xlsx_path, as_attachment=True)




@app.route("/source/<dataset>", defaults={"row_id": "ROW_1"}, methods=["GET"])  # ADDED
@app.route("/source/<dataset>/<path:row_id>", methods=["GET"])  # ADDED
def api_source_row(dataset: str, row_id: str):  # ADDED
    try:
        ctx = _sanitize_json(get_source_row_context(dataset, row_id))
        return Response(json.dumps(ctx, default=str, allow_nan=False), status=200, mimetype="application/json")
    except Exception as exc:
        err = {"error": f"Source lookup error: {type(exc).__name__}: {exc}", "dataset": dataset, "row_id": row_id, "rows": []}
        return Response(json.dumps(err, default=str), status=200, mimetype="application/json")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)