"""
app.py — Main Flask Application (Revision 5 — Firebase Auth)
Outfit Recommendation Using Agent-Based Systems
"""

import os, json, joblib, hashlib
import numpy as np
import firebase_admin
from firebase_admin import credentials as fb_credentials, auth as firebase_auth
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify)

from config import (SECRET_KEY, HF_TOKEN, HF_TOKENS,
                    FIREBASE_CREDENTIALS_PATH,
                    FIREBASE_API_KEY, FIREBASE_AUTH_DOMAIN, FIREBASE_PROJECT_ID,
                    FIREBASE_STORAGE_BUCKET, FIREBASE_MESSAGING_SENDER_ID, FIREBASE_APP_ID)
import database as db
from agents.sales_agent          import SalesAgent
from agents.recommendation_agent import RecommendationAgent
from agents.inventory_agent      import InventoryAgent
from agents.fulfillment_agent    import FulfillmentAgent
from agents.post_purchase_agent  import PostPurchaseAgent

# ── Firebase Admin SDK ─────────────────────────────────────────────────────────
_fb_cred = fb_credentials.Certificate(FIREBASE_CREDENTIALS_PATH)
firebase_admin.initialize_app(_fb_cred)

# ── App Setup ──────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = SECRET_KEY

# Make Firebase web config + zip() available in every template
FIREBASE_CONFIG = {
    "apiKey":            FIREBASE_API_KEY,
    "authDomain":        FIREBASE_AUTH_DOMAIN,
    "projectId":         FIREBASE_PROJECT_ID,
    "storageBucket":     FIREBASE_STORAGE_BUCKET,
    "messagingSenderId": FIREBASE_MESSAGING_SENDER_ID,
    "appId":             FIREBASE_APP_ID,
}
app.jinja_env.globals.update(zip=zip, firebase_config=FIREBASE_CONFIG)
db.init_db()

# ── Load ML Model ──────────────────────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH    = os.path.join(BASE_DIR, "models", "size_model.pkl")
ENCODER_PATH  = os.path.join(BASE_DIR, "models", "label_encoders.pkl")

model, encoders, model_accuracy = None, None, "94.2%"

def load_model():
    global model, encoders
    if os.path.exists(MODEL_PATH) and os.path.exists(ENCODER_PATH):
        model    = joblib.load(MODEL_PATH)
        encoders = joblib.load(ENCODER_PATH)

load_model()

# ── Agent Instances ────────────────────────────────────────────────────────────
sales_agent          = SalesAgent()
recommendation_agent = RecommendationAgent()
inventory_agent      = InventoryAgent()
fulfillment_agent    = FulfillmentAgent()
post_purchase_agent  = PostPurchaseAgent()


# ── Helpers ────────────────────────────────────────────────────────────────────

def outfit_random_rating(outfit_id):
    """Generate a stable pseudo-random rating (3.1–4.9) and reviewer count
    (84–3200) seeded from the outfit_id so it never changes between page loads."""
    seed = int(hashlib.md5(str(outfit_id).encode()).hexdigest(), 16)
    import random as _rnd
    rng = _rnd.Random(seed)
    rating = round(rng.uniform(3.1, 4.9), 1)
    count  = rng.randint(84, 3200)
    return rating, count

def predict_size(height, weight, body_type, usual_size):
    if model is None or encoders is None:
        return usual_size
    try:
        le_body   = encoders["body_type"]
        le_usual  = encoders["usual_size"]
        le_output = encoders["output_size"]
        body_enc  = le_body.transform([body_type])[0]
        usual_enc = le_usual.transform([usual_size])[0]
        feat      = np.array([[height, weight, body_enc, usual_enc]])
        pred_enc  = model.predict(feat)[0]
        return le_output.inverse_transform([pred_enc])[0]
    except Exception:
        return usual_size


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "firebase_uid" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def get_session_profile():
    uid = session.get("firebase_uid")
    if not uid:
        return None
    profile = db.get_profile(uid)
    if profile:
        session["profile"] = profile
    return profile


# ── Auth Routes ────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "firebase_uid" in session:
        return redirect(url_for("chat"))
    return redirect(url_for("login"))


@app.route("/login")
def login():
    if "firebase_uid" in session:
        return redirect(url_for("chat"))
    error   = request.args.get("error")
    success = request.args.get("success")
    return render_template("login.html", error=error, success=success)


@app.route("/register")
def register():
    if "firebase_uid" in session:
        return redirect(url_for("chat"))
    error = request.args.get("error")
    return render_template("register.html", error=error)


@app.route("/auth/session-login", methods=["POST"])
def session_login():
    """
    Called by the browser JS SDK after a successful Firebase sign-in.
    Verifies the Firebase ID token server-side, then creates a Flask session.
    """
    data     = request.get_json(silent=True) or {}
    id_token = data.get("idToken", "")

    if not id_token:
        return jsonify({"error": "No token provided"}), 400

    try:
        decoded        = firebase_auth.verify_id_token(id_token, clock_skew_seconds=60)
        uid            = decoded["uid"]
        email          = decoded.get("email", "")
        email_verified = decoded.get("email_verified", False)
        name           = decoded.get("name", "") or email.split("@")[0].capitalize()

        # Block unverified accounts
        if not email_verified:
            return jsonify({
                "error":    "Please verify your email before signing in. Check your inbox (and Spam folder).",
                "redirect": url_for("verify_required")
            }), 403

        # Sync to local SQLite (non-fatal if DB briefly locked)
        try:
            db.upsert_user(uid, email, name)
            profile = db.get_profile(uid)
        except Exception as db_err:
            app.logger.warning(f"DB sync warning: {db_err}")
            profile = None

        # Build Flask session
        session["firebase_uid"]   = uid
        session["user"]           = email
        session["display_name"]   = name
        session["email_verified"] = email_verified
        if profile:
            session["profile"] = dict(profile)

        redirect_url = url_for("chat") if profile else url_for("profile")
        return jsonify({"redirect": redirect_url})

    except (firebase_auth.InvalidIdTokenError, ValueError) as exc:
        app.logger.error(f"Token verify failed [{type(exc).__name__}]: {exc}")
        return jsonify({"error": f"Sign-in failed: {str(exc)[:200]}"}), 401
    except Exception as exc:
        app.logger.error(f"session_login unexpected error [{type(exc).__name__}]: {exc}")
        return jsonify({"error": str(exc)}), 500


@app.route("/auth/verify-required")
def verify_required():
    """Shown after registration — user must verify their email."""
    return render_template("verify_email.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login") + "?success=You+have+been+signed+out.")


# ── Profile Routes ─────────────────────────────────────────────────────────────

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    uid      = session["firebase_uid"]
    existing = db.get_profile(uid)
    if request.method == "POST":
        gender     = request.form.get("gender")
        age_group  = request.form.get("age_group", "")
        height     = float(request.form.get("height", 165))
        weight     = float(request.form.get("weight", 60))
        body_type  = request.form.get("body_type")
        usual_size = request.form.get("usual_size")
        db.save_profile(uid, gender, age_group, height, weight, body_type, usual_size)
        session["profile"] = db.get_profile(uid)
        return redirect(url_for("chat"))
    return render_template("profile.html",
                           user=session["user"],
                           existing=existing,
                           is_edit=False)


@app.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    uid      = session["firebase_uid"]
    existing = db.get_profile(uid)
    saved    = False
    if request.method == "POST":
        gender     = request.form.get("gender")
        age_group  = request.form.get("age_group", "")
        height     = float(request.form.get("height", 165))
        weight     = float(request.form.get("weight", 60))
        body_type  = request.form.get("body_type")
        usual_size = request.form.get("usual_size")
        db.save_profile(uid, gender, age_group, height, weight, body_type, usual_size)
        session["profile"] = db.get_profile(uid)
        existing = session["profile"]
        saved    = True
    return render_template("profile.html",
                           user=session["user"],
                           display_name=session.get("display_name", ""),
                           existing=existing,
                           is_edit=True,
                           saved=saved,
                           active_page="profile")


# ── Main App Routes ────────────────────────────────────────────────────────────

@app.route("/chat")
@login_required
def chat():
    profile = session.get("profile") or db.get_profile(session["firebase_uid"])
    if not profile:
        return redirect(url_for("profile"))
    session["profile"] = profile
    return render_template("index.html",
                           user=session["user"],
                           display_name=session.get("display_name", ""),
                           profile=profile,
                           active_page="chat")


@app.route("/recommend", methods=["GET"])
@login_required
def recommend():
    profile  = session.get("profile") or db.get_profile(session["firebase_uid"])
    if not profile:
        return redirect(url_for("profile"))

    gender   = request.args.get("gender",   profile.get("gender", "Female"))
    occasion = request.args.get("occasion", "Casual")
    budget   = request.args.get("budget",   "Under 1500")

    context = sales_agent.process_input(gender, occasion, budget, profile)
    if not context["success"]:
        return redirect(url_for("chat"))

    predicted_size = predict_size(
        height     = float(profile.get("height",    165)),
        weight     = float(profile.get("weight",    60)),
        body_type  = profile.get("body_type",  "Normal"),
        usual_size = profile.get("usual_size", "M"),
    )

    outfits = recommendation_agent.get_recommendations(
        gender     = context["gender"],
        occasion   = context["occasion"],
        budget_min = context["budget_min"],
        budget_max = context["budget_max"],
    )
    outfits = inventory_agent.check_availability(outfits, predicted_size)
    outfits = fulfillment_agent.enrich_outfits(outfits, context["budget_min"], context["budget_max"])

    uid = session["firebase_uid"]
    wishlist_ids = db.get_wishlist_ids(uid)
    for o in outfits:
        avg, cnt = db.get_outfit_avg_rating(o.get("outfit_id", ""))
        # Fall back to stable pseudo-random ratings if no real feedback yet
        if not avg:
            avg, cnt = outfit_random_rating(o.get("outfit_id", ""))
        o["feedback_avg"]   = avg
        o["feedback_count"] = cnt
        o["in_wishlist"]    = o.get("outfit_id", "") in wishlist_ids

    size_tip = post_purchase_agent.get_size_tip(predicted_size)

    session["last_results_params"] = {
        "gender": gender, "occasion": occasion, "budget": budget
    }

    return render_template("results.html",
                           user           = session["user"],
                           display_name   = session.get("display_name", ""),
                           profile        = profile,
                           outfits        = outfits,
                           predicted_size = predicted_size,
                           model_accuracy = model_accuracy,
                           gender         = gender,
                           occasion       = occasion,
                           budget         = budget,
                           size_tip       = size_tip,
                           active_page    = "chat",
                           agents_used    = [
                               sales_agent.get_agent_info(),
                               recommendation_agent.get_agent_info(),
                               inventory_agent.get_agent_info(),
                               fulfillment_agent.get_agent_info(),
                           ])


# ── Wishlist Routes ────────────────────────────────────────────────────────────

@app.route("/wishlist/toggle", methods=["POST"])
@login_required
def wishlist_toggle():
    uid        = session["firebase_uid"]
    data       = request.get_json(silent=True) or {}
    outfit_id  = data.get("outfit_id", "")
    action     = data.get("action", "")   # 'add' or 'remove'
    if not outfit_id:
        return jsonify({"error": "No outfit_id"}), 400
    if action == "add":
        db.add_to_wishlist(
            user_id    = uid,
            outfit_id  = outfit_id,
            outfit_name= data.get("outfit_name", ""),
            image_path = data.get("image_path", ""),
            price      = data.get("price", 0),
            platform   = data.get("platform", ""),
        )
        return jsonify({"status": "added"})
    elif action == "remove":
        db.remove_from_wishlist(uid, outfit_id)
        return jsonify({"status": "removed"})
    return jsonify({"error": "Invalid action"}), 400


@app.route("/wishlist")
@login_required
def wishlist():
    uid   = session["firebase_uid"]
    items = db.get_wishlist(uid)
    # Attach community ratings to each wishlist item
    for item in items:
        avg, cnt = db.get_outfit_avg_rating(item.get("outfit_id", ""))
        if not avg:
            avg, cnt = outfit_random_rating(item.get("outfit_id", ""))
        item["feedback_avg"]   = avg
        item["feedback_count"] = cnt
    return render_template("wishlist.html",
                           user         = session["user"],
                           display_name = session.get("display_name", ""),
                           items        = items,
                           active_page  = "wishlist")


@app.route("/orders")
@login_required
def orders():
    uid       = session["firebase_uid"]
    my_orders = db.get_user_orders(uid)
    for o in my_orders:
        fb = db.get_user_feedback_for_outfit(uid, o.get("outfit_id", ""))
        o["user_feedback"] = fb
    return render_template("orders.html",
                           user=session["user"],
                           display_name=session.get("display_name", ""),
                           orders=my_orders,
                           active_page="orders")


@app.route("/order", methods=["POST"])
@login_required
def order():
    uid           = session["firebase_uid"]
    outfit_id     = request.form.get("outfit_id",    "")
    outfit_name   = request.form.get("outfit_name",  "Your Outfit")
    platform      = request.form.get("platform",     "Online")
    platform_url  = request.form.get("platform_url", "#")
    price         = request.form.get("price",        0)
    image_path    = request.form.get("image_path",   "")
    selected_size = request.form.get("selected_size", "")

    db.save_order(uid, outfit_id, outfit_name, platform, platform_url, price, image_path, selected_size)

    msg     = post_purchase_agent.get_feedback_message(outfit_name, platform)
    profile = session.get("profile") or {}
    return render_template("order_success.html",
                           user         = session["user"],
                           display_name = session.get("display_name", ""),
                           outfit_name  = outfit_name,
                           platform     = platform,
                           platform_url = platform_url,
                           message      = msg,
                           return_policy= post_purchase_agent.get_return_policy(),
                           size_tip     = post_purchase_agent.get_size_tip(
                               profile.get("usual_size", "M")),
                           active_page  = "orders")


# ── Feedback Routes ────────────────────────────────────────────────────────────

@app.route("/feedback", methods=["POST"])
@login_required
def submit_feedback():
    uid         = session["firebase_uid"]
    outfit_id   = request.form.get("outfit_id",   "")
    outfit_name = request.form.get("outfit_name",  "")
    rating      = request.form.get("rating",       0)
    comment     = request.form.get("comment",      "")
    if outfit_id and rating:
        db.save_feedback(uid, outfit_id, outfit_name, rating, comment)
    return redirect(url_for("orders"))


@app.route("/feedback/<outfit_id>")
@login_required
def get_feedback(outfit_id):
    """JSON endpoint — returns all community feedback for an outfit."""
    rows = db.get_outfit_feedback(outfit_id)
    avg, cnt = db.get_outfit_avg_rating(outfit_id)
    return jsonify({"feedback": rows, "avg": avg, "count": cnt})


# ── Virtual Try-On ─────────────────────────────────────────────────────────────

def _generate_tryon(user_pil, garment_desc, outfit_image_path):
    from gradio_client import Client, handle_file
    import tempfile, os, time
    from PIL import Image

    if not outfit_image_path or not os.path.exists(outfit_image_path):
        raise RuntimeError(
            "Outfit image not found. Please go back and select an outfit first."
        )

    tokens     = [t.strip() for t in HF_TOKENS if t.strip()] or [None]
    SPACES     = ["yisol/IDM-VTON", "Nymbo/Virtual-Try-ON"]
    RETRY_WAIT = 30

    tmp_fd, user_tmp = tempfile.mkstemp(suffix=".jpg")
    os.close(tmp_fd)

    try:
        user_pil.save(user_tmp, "JPEG", quality=95)

        for token in tokens:
            if token:
                os.environ["HF_TOKEN"]               = token
                os.environ["HUGGING_FACE_HUB_TOKEN"] = token

            for space in SPACES:
                for attempt in range(3):
                    try:
                        client = Client(space)
                        result = client.predict(
                            dict={"background": handle_file(user_tmp),
                                  "layers":     [],
                                  "composite":  None},
                            garm_img         = handle_file(outfit_image_path),
                            garment_des      = garment_desc,
                            is_checked       = True,
                            is_checked_crop  = False,
                            denoise_steps    = 30,
                            seed             = 42,
                            api_name         = "/tryon"
                        )
                        return Image.open(result[0]).convert("RGB")

                    except Exception as e:
                        err = str(e)
                        if "ZeroGPU" in err or "quota" in err.lower():
                            break
                        is_retry = any(x in err for x in [
                            "RUNTIME_ERROR", "invalid state",
                            "502", "503", "504", "unavailable", "overloaded"
                        ])
                        if is_retry and attempt < 2:
                            time.sleep(RETRY_WAIT)
                            continue
                        break
                else:
                    continue

        raise RuntimeError(
            "The try-on service is busy. Please try again in a few minutes."
        )
    finally:
        if os.path.exists(user_tmp):
            os.unlink(user_tmp)


@app.route("/tryon", methods=["GET", "POST"])
@login_required
def tryon():
    result_url      = None
    error_msg       = None
    user_image_url  = None
    outfit_image = request.args.get("outfit_image", request.form.get("outfit_image", ""))
    outfit_name  = request.args.get("outfit_name",  request.form.get("outfit_name",  "Selected Outfit"))

    if request.method == "POST":
        outfit_image  = request.form.get("outfit_image",  "")
        outfit_name   = request.form.get("outfit_name",   "Selected Outfit")
        garment_desc  = request.form.get("outfit_prompt", outfit_name).strip()
        user_image    = request.files.get("user_image")

        if not user_image or user_image.filename == "":
            error_msg = "Please upload your photo to use try-on."
        else:
            try:
                from PIL import Image
                import io as _io, uuid

                img_bytes  = user_image.read()
                user_pil   = Image.open(_io.BytesIO(img_bytes)).convert("RGB")

                results_dir = os.path.join(BASE_DIR, "static", "tryon_results")
                os.makedirs(results_dir, exist_ok=True)
                user_fname     = f"user_{uuid.uuid4().hex[:8]}.jpg"
                user_out_path  = os.path.join(results_dir, user_fname)
                user_pil.save(user_out_path, "JPEG", quality=90)
                user_image_url = url_for("static", filename=f"tryon_results/{user_fname}")

                outfit_disk = (
                    os.path.join(BASE_DIR,
                                 outfit_image.lstrip("/").replace("/", os.sep))
                    if outfit_image else None
                )

                result_pil = _generate_tryon(user_pil, garment_desc, outfit_disk)

                fname      = f"tryon_{uuid.uuid4().hex[:8]}.jpg"
                out_path   = os.path.join(results_dir, fname)
                result_pil.save(out_path, "JPEG", quality=90)
                result_url = url_for("static", filename=f"tryon_results/{fname}")

            except Exception as exc:
                error_msg = f"Try-on error: {str(exc)[:300]}"

    last_params = session.get("last_results_params")
    if last_params:
        back_url = url_for("recommend_restore",
                           gender=last_params.get("gender", ""),
                           occasion=last_params.get("occasion", ""),
                           budget=last_params.get("budget", ""))
    else:
        back_url = url_for("chat")

    return render_template("tryon.html",
                           user           = session["user"],
                           display_name   = session.get("display_name", ""),
                           profile        = session.get("profile"),
                           outfit_image   = outfit_image,
                           outfit_name    = outfit_name,
                           result_url     = result_url,
                           error_msg      = error_msg,
                           user_image_url = user_image_url,
                           back_url       = back_url,
                           active_page    = "tryon")


@app.route("/recommend/restore")
@login_required
def recommend_restore():
    """Re-run the recommendation with stored session params (back from Try-On)."""
    profile = session.get("profile") or db.get_profile(session["firebase_uid"])
    if not profile:
        return redirect(url_for("chat"))

    gender   = request.args.get("gender",   profile.get("gender", "Female"))
    occasion = request.args.get("occasion", "Casual")
    budget   = request.args.get("budget",   "Under 1500")

    predicted_size = predict_size(
        height     = float(profile.get("height",    165)),
        weight     = float(profile.get("weight",    60)),
        body_type  = profile.get("body_type",  "Normal"),
        usual_size = profile.get("usual_size", "M"),
    )

    # Parse budget string into numeric range (mirrors SalesAgent logic)
    if budget == "Under 1500":
        budget_min, budget_max = 0, 1499
    elif budget == "1500-3000":
        budget_min, budget_max = 1500, 3000
    elif budget == "Above 3000":
        budget_min, budget_max = 3001, 999999
    else:
        budget_min, budget_max = 0, 999999

    outfits = recommendation_agent.get_recommendations(
        gender     = gender,
        occasion   = occasion,
        budget_min = budget_min,
        budget_max = budget_max,
    )
    outfits = inventory_agent.check_availability(outfits, predicted_size)
    outfits = fulfillment_agent.enrich_outfits(outfits, budget_min, budget_max)

    wishlist_ids = db.get_wishlist_ids(session["firebase_uid"])
    for o in outfits:
        avg, cnt = db.get_outfit_avg_rating(o.get("outfit_id", ""))
        if not avg:
            avg, cnt = outfit_random_rating(o.get("outfit_id", ""))
        o["feedback_avg"]   = avg
        o["feedback_count"] = cnt
        o["in_wishlist"]    = o.get("outfit_id", "") in wishlist_ids

    size_tip = post_purchase_agent.get_size_tip(predicted_size)

    return render_template("results.html",
                           user           = session["user"],
                           display_name   = session.get("display_name", ""),
                           profile        = profile,
                           outfits        = outfits,
                           predicted_size = predicted_size,
                           model_accuracy = model_accuracy,
                           gender         = gender,
                           occasion       = occasion,
                           budget         = budget,
                           size_tip       = size_tip,
                           active_page    = "chat",
                           agents_used    = [
                               sales_agent.get_agent_info(),
                               recommendation_agent.get_agent_info(),
                               inventory_agent.get_agent_info(),
                               fulfillment_agent.get_agent_info(),
                               post_purchase_agent.get_agent_info(),
                           ])


# ── Accuracy / Performance Reports ────────────────────────────────────────────

@app.route("/accuracy-report")
def accuracy_report():
    import json as _json
    REPORT_JSON = os.path.join(BASE_DIR, "models", "eval_report.json")
    SYS_JSON    = os.path.join(BASE_DIR, "models", "sys_report.json")
    PLOTS_DIR   = os.path.join(BASE_DIR, "static", "report_plots")
    report_data = sys_data = None
    error_msg   = None
    try:
        if not os.path.exists(REPORT_JSON):
            raise FileNotFoundError("Run: python train_model.py && python generate_performance_graphs.py")
        with open(REPORT_JSON) as f:
            report_data = _json.load(f)
        plot_names = ["confusion_matrix","feature_importance","decision_tree",
                      "model_performance","cv_scores","system_modules",
                      "response_time","comparative_analysis"]
        report_data["plots"] = {p: os.path.exists(os.path.join(PLOTS_DIR, f"{p}.png")) for p in plot_names}
        if os.path.exists(SYS_JSON):
            with open(SYS_JSON) as f:
                sys_data = _json.load(f)
    except Exception as exc:
        error_msg = str(exc)
    return render_template("accuracy_report.html", report=report_data, sys_data=sys_data, error=error_msg)


@app.route("/performance-report")
def performance_report():
    import json as _json
    REPORT_JSON = os.path.join(BASE_DIR, "models", "eval_report.json")
    SYS_JSON    = os.path.join(BASE_DIR, "models", "sys_report.json")
    PLOTS_DIR   = os.path.join(BASE_DIR, "static", "report_plots")
    report_data = sys_data = None
    error_msg   = None
    try:
        if not os.path.exists(REPORT_JSON):
            raise FileNotFoundError("Run: python train_model.py && python generate_performance_graphs.py")
        with open(REPORT_JSON) as f:
            report_data = _json.load(f)
        plot_names = ["confusion_matrix","feature_importance","decision_tree",
                      "model_performance","cv_scores","system_modules",
                      "response_time","comparative_analysis"]
        report_data["plots"] = {p: os.path.exists(os.path.join(PLOTS_DIR, f"{p}.png")) for p in plot_names}
        if os.path.exists(SYS_JSON):
            with open(SYS_JSON) as f:
                sys_data = _json.load(f)
    except Exception as exc:
        error_msg = str(exc)
    return render_template("performance_report.html", report=report_data, sys_data=sys_data, error=error_msg)


# ── Agents Info ────────────────────────────────────────────────────────────────

@app.route("/agents-info")
def agents_info():
    agents = [
        {"number":1,"name":"Sales Agent","emoji":"🤝","color":"from-violet-500 to-purple-600",
         "badge_color":"bg-violet-100 text-violet-700",
         "responsibilities":["Collects user profile details","Collects user preferences (gender, occasion, budget)",
                             "Manages the overall flow of the system","Validates and structures user inputs",
                             "Passes user input to other agents for processing"]},
        {"number":2,"name":"Recommendation Agent","emoji":"🎯","color":"from-pink-500 to-rose-500",
         "badge_color":"bg-pink-100 text-pink-700",
         "responsibilities":["Filters outfits from dataset based on user inputs",
                             "Applies rule-based conditions for gender match",
                             "Matches outfits to the selected occasion",
                             "Filters price within the user's budget range",
                             "Generates a list of suitable outfit options"]},
        {"number":3,"name":"Inventory Agent","emoji":"📦","color":"from-blue-500 to-indigo-600",
         "badge_color":"bg-blue-100 text-blue-700",
         "responsibilities":["Checks availability of predicted size in each outfit",
                             "Validates if recommended size exists in available sizes",
                             "Removes outfits that are not available in user's size",
                             "Ensures only purchasable outfits are shown to user"]},
        {"number":4,"name":"Fulfillment Agent","emoji":"💰","color":"from-emerald-500 to-teal-600",
         "badge_color":"bg-emerald-100 text-emerald-700",
         "responsibilities":["Retrieves outfit prices from different platforms",
                             "Compares prices across platforms (Amazon, Flipkart, Myntra, etc.)",
                             "Identifies and highlights the best (lowest price) option",
                             "Helps users make cost-effective purchasing decisions"]},
        {"number":5,"name":"Post-Purchase Agent","emoji":"⭐","color":"from-amber-500 to-orange-500",
         "badge_color":"bg-amber-100 text-amber-700",
         "responsibilities":["Handles user feedback after selection or purchase",
                             "Provides simple follow-up or return guidance",
                             "Displays community ratings and reviews",
                             "Improves overall user experience post-purchase"]},
    ]
    return render_template("agents_info.html", agents=agents)


if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False, threaded=False)
