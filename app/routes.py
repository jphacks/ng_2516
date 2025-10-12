from flask import Blueprint, render_template, request

bp = Blueprint("main", __name__)

# 固定: 名古屋→栄
NAGOYA = {"lat": 35.170915, "lon": 136.881537, "name": "名古屋"}
SAKAE  = {"lat": 35.170915, "lon": 136.908619, "name": "栄"}

@bp.route("/", methods=["GET"])
def select_page():
    """1) チェックボックスでカテゴリを選ぶページ"""
    categories = [
        ("relax_photo", "癒し＆フォトスポット系"),
        ("art_culture", "アート＆カルチャー系"),
        ("town_human", "町並み＆人情スポット系"),
    ]
    return render_template("index.html", categories=categories)

@bp.route("/route", methods=["POST"])
def show_route():
    """2) 選択結果を受けて、ダミーの経路データを作って地図表示"""
    selected = request.form.getlist("categories")

    # --- ここは後でみなさんのロジックに置き換えます ---
    # とりあえず依頼のフォーマット例をそのまま返すダミー
    # （座標は例なので地理的に正確でなくてOK）
    route_data = {
        "status": "OK",
        "total_distance_m": 15485,
        "total_distance_km": 15.48,
        "total_duration_s": 3211,
        "stops": [
   
            {"lat": "35.1709896", "lon": "136.908468", "name": "経由地1", "time": "300"},
            {"lat":  "35.1636267", "lon": "136.9002975", "name": "経由地2", "time": "120"},
        ],
        # 参考: フロントで扱いやすいよう start/end も明示
        "start": NAGOYA,
        "end": SAKAE,
        "selected_categories": selected,
    }
    # ----------------------------------------------------

    return render_template("map.html", route_data=route_data)
