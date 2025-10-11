#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

# ディレクトリ作成
mkdir -p app/templates app/static tests

# --- app/__init__.py ---
cat > app/__init__.py << 'EOF'
from flask import Flask
from .routes import bp

def create_app():
    app = Flask(__name__)
    app.register_blueprint(bp)
    return app
EOF

# --- app/routes.py ---
cat > app/routes.py << 'EOF'
from flask import Blueprint, jsonify, render_template

bp = Blueprint("main", __name__)

@bp.route("/")
def index():
    return render_template("index.html")

@bp.route("/api/hello")
def hello():
    return jsonify(message="Hello, Flask!")
EOF

# --- app/templates/index.html ---
cat > app/templates/index.html << 'EOF'
<!doctype html>
<html lang="ja">
  <head>
    <meta charset="utf-8">
    <title>Flask Test</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
  </head>
  <body>
    <h1>Hello, Flask!</h1>
  </body>
</html>
EOF

# --- app/static/style.css ---
cat > app/static/style.css << 'EOF'
body {
  font-family: sans-serif;
  background: #fdfdfd;
  color: #333;
  text-align: center;
}
EOF

# --- tests/test_app.py ---
cat > tests/test_app.py << 'EOF'
import pytest
from app import create_app

@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_index(client):
    res = client.get("/")
    assert res.status_code == 200

def test_api_hello(client):
    res = client.get("/api/hello")
    assert res.status_code == 200
    data = res.get_json()
    assert data["message"] == "Hello, Flask!"
EOF

echo "✅ Flask 用の app/ と tests/ ディレクトリを作成しました。"
echo "   - app/__init__.py, routes.py, templates/, static/"
echo "   - tests/test_app.py"
