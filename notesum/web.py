"""Small Flask app: paste notes in a browser or POST them to /api/summarize."""

from __future__ import annotations

from flask import Flask, jsonify, render_template_string, request

from . import summarize

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Note Summarizer</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 16px;color:#1a1a1a}
 textarea{width:100%;min-height:220px;font:inherit;padding:12px;border:1px solid #bbb;border-radius:8px}
 button{margin-top:12px;padding:10px 18px;border:0;border-radius:8px;background:#1d4ed8;color:#fff;font-weight:600;cursor:pointer}
 .card{background:#f6f7f9;border-radius:10px;padding:16px 20px;margin-top:24px}
 h2{font-size:1rem;margin:16px 0 6px} .tag{font-size:.75rem;font-weight:700;padding:2px 6px;border-radius:4px;background:#e5e7eb}
 .high{background:#fee2e2;color:#991b1b} .medium{background:#fef3c7;color:#92400e} .low{background:#dcfce7;color:#166534}
 .err{color:#b91c1c}
</style></head><body>
<h1>Call Note Summarizer</h1>
<p>Paste raw notes from a client call. You get a CRM-ready summary and next steps.</p>
<form method="post">
 <label for="notes">Call notes</label>
 <textarea id="notes" name="notes" required>{{ notes }}</textarea>
 <button type="submit">Summarize</button>
</form>
{% if error %}<p class="err">{{ error }}</p>{% endif %}
{% if result %}
<div class="card">
 <h2>Summary</h2><p>{{ result.summary }}</p>
 {% for title, items in [("Client needs", result.client_needs), ("Objections", result.objections), ("Amounts", result.amounts), ("Dates", result.dates)] %}
  {% if items %}<h2>{{ title }}</h2><ul>{% for i in items %}<li>{{ i }}</li>{% endfor %}</ul>{% endif %}
 {% endfor %}
 <h2>Follow-ups</h2>
 <ul>{% for f in result.follow_ups %}<li><span class="tag {{ f.priority }}">{{ f.priority|upper }}</span> {{ f.action }} <small>(within {{ f.due_in_days }}d)</small></li>{% endfor %}</ul>
 <p><small>Sentiment: {{ result.sentiment }} · engine: {{ result.engine }}</small></p>
</div>
{% endif %}
</body></html>"""

MAX_CHARS = 20_000


def create_app() -> Flask:
    app = Flask(__name__)

    @app.route("/", methods=["GET", "POST"])
    def index():
        notes, result, error = "", None, None
        if request.method == "POST":
            notes = request.form.get("notes", "")
            if len(notes) > MAX_CHARS:
                error = f"Notes are too long (max {MAX_CHARS:,} characters)."
            else:
                try:
                    result = summarize(notes)
                except ValueError as exc:
                    error = str(exc)
        return render_template_string(PAGE, notes=notes, result=result, error=error)

    @app.post("/api/summarize")
    def api_summarize():
        data = request.get_json(silent=True) or {}
        notes = data.get("notes", "")
        engine = data.get("engine", "auto")
        if not isinstance(notes, str) or not notes.strip():
            return jsonify(error="'notes' must be a non-empty string"), 400
        if len(notes) > MAX_CHARS:
            return jsonify(error=f"'notes' is longer than {MAX_CHARS} characters"), 413
        if engine not in ("auto", "claude", "rules"):
            return jsonify(error="'engine' must be auto, claude or rules"), 400
        return jsonify(summarize(notes, engine=engine).to_dict())

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


if __name__ == "__main__":
    create_app().run(debug=False, port=5000)
