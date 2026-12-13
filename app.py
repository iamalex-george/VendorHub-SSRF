import os
import secrets
from urllib.parse import urlparse
from datetime import timedelta
from functools import wraps

from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    g,
)

from flask_wtf.csrf import CSRFProtect

from modules.auth import authenticate_user
from database.db import resolve_workspace


from database.document_repository import (
    save_document,
    get_user_documents,
    get_lab_state,
    mark_lab_solved,
    reset_lab,
)

from modules.document_fetcher_vulnerable import (
    fetch_document,
    DocumentFetchError,
)


app = Flask(__name__)

secret_key = os.environ.get("VENDORHUB_SECRET_KEY")

if not secret_key:
    raise RuntimeError(
        "VENDORHUB_SECRET_KEY environment variable is required."
    )

app.config.update(
    SECRET_KEY=secret_key,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=os.environ.get(
        "VENDORHUB_HTTPS", "0"
    ) == "1",
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)

csrf = CSRFProtect(app)

WORKSPACE_COOKIE_NAME = "vendorhub_workspace"
WORKSPACE_COOKIE_MAX_AGE = 365 * 24 * 60 * 60
WORKSPACE_COOKIE_SECURE = app.config["SESSION_COOKIE_SECURE"]


@app.before_request
def identify_browser_workspace():
    """Resolve a persistent workspace for the current browser."""
    raw_token = request.cookies.get(WORKSPACE_COOKIE_NAME)

    if (
        not raw_token
        or len(raw_token) != 43
        or not raw_token.isascii()
        or not all(char.isalnum() or char in "_-" for char in raw_token)
    ):
        raw_token = secrets.token_urlsafe(32)
        g.workspace_cookie_needs_setting = True
    else:
        g.workspace_cookie_needs_setting = False

    g.workspace_token = raw_token
    g.workspace_id = resolve_workspace(raw_token)


@app.after_request
def persist_browser_workspace(response):
    """Persist the browser's workspace identity in an independent cookie."""
    if getattr(g, "workspace_cookie_needs_setting", False):
        response.set_cookie(
            WORKSPACE_COOKIE_NAME,
            g.workspace_token,
            max_age=WORKSPACE_COOKIE_MAX_AGE,
            httponly=True,
            secure=WORKSPACE_COOKIE_SECURE,
            samesite="Lax",
        )

    return response


def login_required(view):
    """Restrict access to authenticated users."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped_view


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        user = authenticate_user(username, password)

        if user:
            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session.permanent = True

            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]

    documents = get_user_documents(g.workspace_id)
    lab_state = get_lab_state(g.workspace_id)

    play_success_sound = session.pop("lab_just_solved", False)

    return render_template(
        "dashboard.html",
        username=session["username"],
        documents=documents,
        lab_state=lab_state,
        play_success_sound=play_success_sound,
        test_document_url=(
            f"http://{os.environ.get('VENDORHUB_TEST_HOST', '127.0.0.1')}:8001/document"
        )
    )


@app.route("/lab/status", methods=["GET"])
@login_required
def lab_status():
    """Return the current lab completion state for dashboard polling."""
    state = get_lab_state(g.workspace_id)

    return jsonify({
        "solved": bool(state and state["solved"]),
        "solved_at": state["solved_at"] if state else None
    })


@app.route("/documents/fetch", methods=["POST"])
@login_required
def fetch_document_route():
    wants_json = "application/json" in request.headers.get("Accept", "").lower()

    title = request.form.get("title", "").strip()
    document_url = request.form.get("document_url", "").strip()

    if not title or len(title) > 120 or not document_url:
        message = "Please provide a valid document title and URL."
        if wants_json:
            return jsonify({
                "status": "error",
                "message": message
            }), 400

        flash(message, "error")
        return redirect(url_for("dashboard"))

    try:
        result = fetch_document(document_url)

        save_document(
            user_id=session["user_id"],
            workspace_id=g.workspace_id,
            title=title,
            source_url=document_url,
            fetched_content=result["content"]
        )

        final_url = urlparse(result['final_url'])
        exploit_success = (
            result['redirect_count'] > 0
            and final_url.hostname == os.environ.get(
                "VENDORHUB_RESTRICTED_HOST", "127.0.0.1"
            )
            and final_url.port == 8002
            and final_url.path == '/document'
        )

        if exploit_success:
            current_lab_state = get_lab_state(g.workspace_id)

            if not current_lab_state or not current_lab_state["solved"]:
                mark_lab_solved(g.workspace_id)
                session["lab_just_solved"] = True

            message = "Congratulations! You have solved the SSRF lab."
            flash(message, "success")
        else:
            message = "Document fetched and saved successfully."
            flash(message, "success")

        current_lab_state = get_lab_state(g.workspace_id)
        lab_solved = bool(
            current_lab_state and current_lab_state["solved"]
        )

        if wants_json:
            return jsonify({
                "status": "success",
                "message": message,
                "document_saved": True,
                "exploit_success": exploit_success,
                "lab_solved": lab_solved,
                "redirect_count": result["redirect_count"],
                "final_url": result["final_url"]
            }), 200

    except DocumentFetchError as error:
        if wants_json:
            return jsonify({
                "status": "error",
                "message": str(error),
                "document_saved": False,
                "exploit_success": False
            }), 400

        flash(str(error), "error")

    return redirect(url_for("dashboard"))


@app.route("/lab/reset", methods=["POST"])
@login_required
def reset_lab_route():
    reset_lab(g.workspace_id)
    session.pop("lab_just_solved", None)

    flash("The lab has been reset. You can try again.", "success")

    return redirect(url_for("dashboard"))


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(
        host=os.environ.get("VENDORHUB_APP_HOST", "127.0.0.1"),
        port=5000,
        debug=False,
    )
