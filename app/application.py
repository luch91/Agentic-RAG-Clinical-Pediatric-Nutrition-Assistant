# app/application.py
import os
import sys
import uuid
import json
import datetime
import io
import csv
from pathlib import Path
from typing import Dict, Any
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common.logger import get_logger
from app.components.llm_response_manager import LLMResponseManager
from app.components.hybrid_retriever import init_retriever, _retriever_manager
from app.components.vector_store import load_vector_store

logger = get_logger(__name__)

# Flask app
app = Flask(__name__)
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
origins = [o.strip() for o in cors_origins.split(",") if o.strip()]
CORS(app, resources={r"/*": {"origins": origins}})
app.config["UPLOAD_FOLDER"] = Path("user_uploads")
app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)

# Instantiate core managers with progress logging
logger.info("=" * 80)
logger.info("INITIALIZING NUTRITION RAG CHATBOT")
logger.info("=" * 80)
logger.info("Step 1/3: Loading DistilBERT classification model...")
logger.info("           (This may take 1-2 minutes on first startup)")

llm = LLMResponseManager(dri_table_path="data/dri_table.csv")

logger.info("Step 2/3: Classification model loaded successfully!")
logger.info("Step 3/3: Loading vector store and retriever...")

# Try to initialize retrieval (FAISS + BM25). Tolerate failures and continue.
vector_store_available = False
try:
    vector_store = load_vector_store()
    if vector_store:
        init_retriever(vector_store)
        vector_store_available = True
        logger.info("✅ Vector store and retriever initialized successfully")
    else:
        logger.warning("⚠️ Vector store not found. Running in FALLBACK MODE (no RAG retrieval)")
except FileNotFoundError as e:
    logger.error(f"❌ Vector store files not found: {str(e)}")
    logger.warning("⚠️ Running in FALLBACK MODE - RAG features disabled")
except Exception as e:
    logger.error(f"❌ Failed to load vector store: {str(e)}")
    logger.warning("⚠️ Running in FALLBACK MODE - RAG features disabled")

# Startup complete
logger.info("=" * 80)
logger.info("CHATBOT INITIALIZATION COMPLETE!")
if vector_store_available:
    logger.info("All components loaded successfully")
else:
    logger.warning("Running in FALLBACK MODE (retrieval disabled)")
logger.info("=" * 80)

# Health and uptime
START_TIME = datetime.datetime.utcnow()

def _generate_meal_plan_csv(meal_plan: Dict[str, Any], session: Dict[str, Any]) -> str:
    """Generate CSV export of meal plan."""
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow(["3-Day Therapeutic Meal Plan"])
    writer.writerow([f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"])
    writer.writerow([])

    # Patient info
    slots = session.get("slots", {})
    writer.writerow(["Patient Information"])
    writer.writerow(["Age", slots.get("age", "N/A")])
    writer.writerow(["Sex", slots.get("sex", "N/A")])
    writer.writerow(["Weight (kg)", slots.get("weight_kg", "N/A")])
    writer.writerow(["Height (cm)", slots.get("height_cm", "N/A")])
    writer.writerow(["Diagnosis", slots.get("diagnosis", "N/A")])
    writer.writerow([])

    # Meal plan table
    writer.writerow(["Day", "Meal", "Time", "Foods", "Energy (kcal)", "Protein (g)", "CHO (g)", "Fat (g)", "Fiber (g)", "Notes"])

    for day_data in meal_plan.get("days", []):
        day_num = day_data["day"]
        for meal in day_data["meals"]:
            foods_str = "; ".join([f"{f['food']} ({f['serving']})" for f in meal.get("foods", [])])
            nutrients = meal.get("nutrient_totals", {})

            writer.writerow([
                day_num,
                meal["meal"],
                meal.get("time", ""),
                foods_str,
                round(nutrients.get("energy", 0), 1),
                round(nutrients.get("protein", 0), 1),
                round(nutrients.get("carbohydrate", 0), 1),
                round(nutrients.get("fat", 0), 1),
                round(nutrients.get("fiber", 0), 1),
                meal.get("timing_note", "")
            ])

        # Daily totals
        totals = day_data.get("daily_totals", {})
        writer.writerow([
            day_num,
            "DAILY TOTAL",
            "",
            "",
            round(totals.get("energy", 0), 1),
            round(totals.get("protein", 0), 1),
            round(totals.get("carbohydrate", 0), 1),
            round(totals.get("fat", 0), 1),
            round(totals.get("fiber", 0), 1),
            f"Compliance: {day_data.get('compliance', 0)}%"
        ])
        writer.writerow([])

    # Summary
    summary = meal_plan.get("summary", {})
    writer.writerow(["Summary"])
    writer.writerow(["Total meals", summary.get("total_meals", 0)])
    writer.writerow(["Average compliance", f"{summary.get('average_compliance', 0)}%"])
    writer.writerow(["Status", summary.get("status", "")])

    # Medication notes
    if meal_plan.get("medication_notes"):
        writer.writerow([])
        writer.writerow(["Medication Reminders"])
        for note in meal_plan["medication_notes"]:
            writer.writerow([note])

    return output.getvalue()

def _generate_meal_plan_pdf_markdown(meal_plan: Dict[str, Any], session: Dict[str, Any]) -> str:
    """Generate markdown for PDF export (simplified - full PDF needs reportlab)."""
    lines = ["# 3-Day Therapeutic Meal Plan\n"]
    lines.append(f"**Generated:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # Patient info
    slots = session.get("slots", {})
    lines.append("## Patient Information")
    lines.append(f"- Age: {slots.get('age', 'N/A')}")
    lines.append(f"- Sex: {slots.get('sex', 'N/A')}")
    lines.append(f"- Weight: {slots.get('weight_kg', 'N/A')} kg")
    lines.append(f"- Height: {slots.get('height_cm', 'N/A')} cm")
    lines.append(f"- Diagnosis: {slots.get('diagnosis', 'N/A')}\n")

    # Use existing formatter from meal_plan_generator
    from app.components.meal_plan_generator import MealPlanGenerator
    meal_gen = MealPlanGenerator()
    lines.append(meal_gen.format_meal_plan_for_display(meal_plan))

    return "\n".join(lines)

# -------------------------
# Endpoints
# -------------------------
@app.route("/health", methods=["GET"])
def health():
    uptime = (datetime.datetime.utcnow() - START_TIME).total_seconds()
    return jsonify({
        "status": "ok",
        "uptime_seconds": int(uptime),
        "vector_store_available": _retriever_manager.is_available(),
        "timestamp": datetime.datetime.utcnow().isoformat()
    })

@app.route("/chat", methods=["POST"])
def chat():
    """
    Expects JSON: {"session_id": <str optional>, "query": <str>}
    Returns: {"response": <LLM manager response dict>, "session_id": <id>, "profile": {...}}
    """
    try:
        if not request.is_json:
            return jsonify({"error": "request must be application/json"}), 415
        payload = request.get_json()
        session_id = payload.get("session_id") or str(uuid.uuid4())
        query = payload.get("query", "")
        if not query:
            return jsonify({"error": "query field required"}), 400

        # Ensure session exists
        llm._get_session(session_id)

        # Call LLMResponseManager — this performs classification -> retrieval -> generation pipeline
        response = llm.handle_user_query(session_id, query)

        # Also return a lightweight profile snapshot for UI
        sess = llm._get_session(session_id)
        profile = {
            "name": sess["slots"].get("name"),
            "age": sess["slots"].get("age"),
            "height": sess["slots"].get("height_cm"),
            "weight": sess["slots"].get("weight_kg"),
            "diagnosis": sess["slots"].get("diagnosis"),
            "therapy_area": sess["slots"].get("therapy_area"),
            "biomarkers": sess.get("lab_results") or sess.get("slots", {}).get("biomarkers_detailed", {})
        }

        out = {"response": response, "session_id": session_id, "profile": profile}
        return jsonify(out)
    except Exception as e:
        logger.exception("Chat endpoint error: %s", e)
        return jsonify({"error": str(e)}), 500

@app.route("/upload", methods=["POST"])
def upload():
    """
    Multipart upload: form fields: session_id (optional). file under 'file'
    Saves to user_uploads/ and records path in session slots uploaded_lab_file.
    """
    try:
        session_id = request.form.get("session_id") or request.args.get("session_id") or str(uuid.uuid4())
        if "file" not in request.files:
            return jsonify({"error": "no file part"}), 400
        f = request.files["file"]
        if f.filename == "":
            return jsonify({"error": "empty filename"}), 400

        # sanitize and save
        filename = f"{session_id}{uuid.uuid4().hex}{Path(f.filename).name}"
        save_path = app.config["UPLOAD_FOLDER"] / filename
        f.save(save_path)

        # record in session slots
        sess = llm._get_session(session_id)
        sess["slots"]["uploaded_lab_file"] = str(save_path)

        logger.info("Saved upload %s for session %s", save_path, session_id)
        return jsonify({"ok": True, "message": f"Uploaded {filename}", "session_id": session_id})
    except Exception as e:
        logger.exception("Upload error: %s", e)
        return jsonify({"error": str(e)}), 500

@app.route("/parse_labs", methods=["POST"])
def parse_labs():
    """
    Placeholder lab parser. In production replace with OCR + regex mapping.
    Expects JSON {"session_id": <id>}
    Returns {"extracted": {biomarker: {"value":..,"unit":..}}, "session_id":...}
    """
    try:
        payload = request.get_json() or {}
        session_id = payload.get("session_id") or request.args.get("session_id")
        if not session_id:
            return jsonify({"error": "session_id required"}), 400

        sess = llm._get_session(session_id)

        # find uploaded file
        uploaded = sess["slots"].get("uploaded_lab_file")
        if not uploaded:
            return jsonify({"error": "no uploaded lab file for session"}), 400

        # === Placeholder extraction: simulate parsing ===
        # Replace this block with your OCR pipeline (eg. Tesseract or Vision API) + regex extraction
        # We'll pretend we extracted HbA1c and glucose for demonstration
        extracted = {
            "HbA1c": {"value": 8.5, "unit": "%"},
            "glucose": {"value": 150, "unit": "mg/dL"}
        }

        # update session slots
        sess.setdefault("slots", {})
        sess.setdefault("slots", {}).setdefault("biomarkers_detailed", {})
        for k, v in extracted.items():
            sess["slots"]["biomarkers_detailed"][k.lower()] = {"value": v["value"], "unit": v["unit"], "raw": f"{k} {v['value']}{v['unit']}"}

        # Also append to parsed lab_results for LLMResponseManager convenience
        sess.setdefault("lab_results", [])
        sess["lab_results"].append(extracted)

        logger.info("Parsed labs for session %s -> %s", session_id, list(extracted.keys()))
        return jsonify({"extracted": extracted, "session_id": session_id})
    except Exception as e:
        logger.exception("parse_labs error: %s", e)
        return jsonify({"error": str(e)}), 500

@app.route("/mealplan", methods=["POST"])
def mealplan():
    """
    Generate 3-day meal plan.
    Accepts JSON {session_id, accept: bool}
    Returns {"result": <manager result>}
    """
    try:
        payload = request.get_json() or {}
        session_id = payload.get("session_id")
        if not session_id:
            return jsonify({"error": "session_id required"}), 400
        accept = bool(payload.get("accept", False))

        # call into LLMResponseManager
        result = llm.request_3day_meal_plan(session_id, accept=accept)
        return jsonify({"result": result, "session_id": session_id})
    except Exception as e:
        logger.exception("mealplan error: %s", e)
        return jsonify({"error": str(e)}), 500

@app.route("/profile", methods=["GET"])
def profile():
    """
    Return a lightweight profile summary for a session: ?session_id=...
    """
    try:
        session_id = request.args.get("session_id")
        if not session_id:
            return jsonify({"error": "session_id required"}), 400
        sess = llm._get_session(session_id)
        profile = {
            "name": sess["slots"].get("name"),
            "age": sess["slots"].get("age"),
            "height": sess["slots"].get("height_cm"),
            "weight": sess["slots"].get("weight_kg"),
            "diagnosis": sess["slots"].get("diagnosis"),
            "therapy_area": sess["slots"].get("therapy_area"),
            "biomarkers": sess.get("lab_results") or sess.get("slots", {}).get("biomarkers_detailed", {})
        }
        return jsonify({"profile": profile, "session_id": session_id})
    except Exception as e:
        logger.exception("profile error: %s", e)
        return jsonify({"error": str(e)}), 500

@app.route("/profile_card", methods=["GET"])
def profile_card():
    """
    Return the Profile Summary Card for therapy queries.
    GET /profile_card?session_id=<id>
    Returns: {
        "card": <formatted markdown string>,
        "current_step": <int 0-7>,
        "completed_steps": [1, 2, 3],
        "is_complete": <bool>,
        "session_id": <id>
    }
    """
    try:
        session_id = request.args.get("session_id")
        if not session_id:
            return jsonify({"error": "session_id required"}), 400

        sess = llm._get_session(session_id)

        # Check if therapy flow state exists
        therapy_state = sess.get("therapy_flow_state")
        if not therapy_state or "card" not in therapy_state:
            return jsonify({
                "card": None,
                "current_step": 0,
                "completed_steps": [],
                "is_complete": False,
                "message": "No therapy flow in progress",
                "session_id": session_id
            })

        # Get profile card from therapy state
        card = therapy_state["card"]

        # Format card for display
        card_display = card.format_for_display()

        return jsonify({
            "card": card_display,
            "current_step": len(card.completed_steps),
            "completed_steps": card.completed_steps,
            "is_complete": card.is_complete(),
            "session_id": session_id
        })

    except Exception as e:
        logger.exception("profile_card error: %s", e)
        return jsonify({"error": str(e)}), 500

@app.route("/meal_plan/export", methods=["POST"])
def export_meal_plan():
    """
    Export meal plan as CSV or markdown.
    POST /meal_plan/export
    Body: {"session_id": <id>, "format": "csv" or "markdown"}
    Returns: File download
    """
    try:
        data = request.get_json() or {}
        session_id = data.get("session_id")
        format_type = data.get("format", "csv").lower()

        if not session_id:
            return jsonify({"error": "session_id required"}), 400

        if format_type not in ["csv", "markdown"]:
            return jsonify({"error": "format must be 'csv' or 'markdown'"}), 400

        sess = llm._get_session(session_id)

        # Get meal plan from therapy flow state
        therapy_state = sess.get("therapy_flow_state")
        if not therapy_state:
            return jsonify({"error": "No therapy flow in progress"}), 404

        # Check if meal plan exists in the last response
        # Meal plans are stored in payload after Step 7
        meal_plan = sess.get("last_meal_plan")
        if not meal_plan:
            return jsonify({"error": "No meal plan available for export"}), 404

        # Generate export
        if format_type == "csv":
            csv_data = _generate_meal_plan_csv(meal_plan, sess)
            headers = {"Content-Disposition": f"attachment;filename=meal_plan_{session_id[:8]}.csv"}
            audit = sess.get("meal_plan_audit")
            if audit:
                headers["X-Mealplan-Audit"] = json.dumps(audit, ensure_ascii=True)
            return Response(
                csv_data,
                mimetype='text/csv',
                headers=headers
            )
        else:  # markdown
            pdf_markdown = _generate_meal_plan_pdf_markdown(meal_plan, sess)
            # For now, return markdown (PDF generation requires reportlab/weasyprint)
            # TODO: Add actual PDF generation with reportlab
            headers = {"Content-Disposition": f"attachment;filename=meal_plan_{session_id[:8]}.md"}
            audit = sess.get("meal_plan_audit")
            if audit:
                headers["X-Mealplan-Audit"] = json.dumps(audit, ensure_ascii=True)
            return Response(
                pdf_markdown,
                mimetype='text/markdown',
                headers=headers
            )

    except Exception as e:
        logger.exception("export_meal_plan error: %s", e)
        return jsonify({"error": str(e)}), 500

# Static file serving helper (optional) for uploads
@app.route("/uploads/<path:filename>", methods=["GET"])
def serve_upload(filename):
    try:
        return send_from_directory(str(app.config["UPLOAD_FOLDER"]), filename, as_attachment=False)
    except Exception as e:
        logger.exception("serve_upload error: %s", e)
        return jsonify({"error": str(e)}), 404

# -------------------------
# Run as script
# -------------------------
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    logger.info(f"Starting Clinical Nutrition Assistant Flask Backend on port {port}")
    logger.info(f"Vector store available: {vector_store_available}")
    logger.info(f"Retriever available: {_retriever_manager.is_available()}")
    logger.info(f"Access the API at: http://127.0.0.1:{port}")
    logger.info(f"Health check: http://127.0.0.1:{port}/health")
    app.run(host="127.0.0.1", port=port, debug=False)
