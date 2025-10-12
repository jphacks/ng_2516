import requests
import json
import os
# APIキーを環境変数から取得
API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY") 
if not API_KEY:
    # キーが設定されていない場合はエラーを出す
    raise ValueError("環境変数 'GOOGLE_MAPS_API_KEY' が設定されていません。")
DIRECTIONS_BASE_URL = "https://maps.googleapis.com/maps/api/directions/json"

def get_optimized_route(start_coord: str, end_coord: str, stop_coords: list) -> dict:
    """
    経由地の順序を最適化し、最適なルートと総距離・時間を計算する関数（Directions API使用）

    :param start_coord: 出発地の緯度経度文字列
    :param end_coord: 目的地の緯度経度文字列
    :param stop_coords: 経由地の緯度経度文字列のリスト
    :return: 最適化されたルート情報（総距離、総時間、最適化された経由地の順番など）
    """
    
    # 経由地を 'via:緯度,経度' の形式でリストにし、'|'で結合
    waypoints_str = "|".join(stop_coords)
    
    params = {
        "origin": start_coord,
        "destination": end_coord,
        "waypoints": f"optimize:true|{waypoints_str}", # 最適化フラグと経由地
        "key": API_KEY,
        "mode": "driving",
        "language": "ja"
    }

    try:
        response = requests.get(DIRECTIONS_BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()

        if data["status"] != "OK":
            print(f"APIエラー: {data.get('error_message', 'Unknown error')}")
            return {"status": data["status"]}

        # Directions APIのルート結果は "routes" の最初の要素に格納されている
        route = data["routes"][0]
        
        # 総距離と総所要時間は legs（区間）の合計から算出する必要がある
        total_distance_m = sum(leg["distance"]["value"] for leg in route["legs"])
        total_duration_s = sum(leg["duration"]["value"] for leg in route["legs"])
        
        # 最適化された経由地の順番（元のリストのインデックス）を取得
        # returned_order = [0, 1, 2] -> 経由地のインデックス
        waypoint_order = route.get("waypoint_order") 

        return {
            "status": "OK",
            "total_distance_m": total_distance_m,
            "total_duration_s": total_duration_s,
            "optimized_order_indices": waypoint_order, # 最適化された経由地の元のインデックス
            "summary_route": route["summary"]
        }

    except requests.exceptions.RequestException as e:
        print(f"リクエストエラーが発生しました: {e}")
        return {"status": "REQUEST_ERROR"}

# --- 実行例 ---
# A: 東京タワー (35.6586,139.7454) - 出発地
# B: 靖国神社 (35.6946,139.7431) - 経由点1
# C: 上野動物園 (35.7171,139.7714) - 経由点2
# D: 東京スカイツリー (35.7101,139.8105) - 目的地

start = "35.6586,139.7454"
end = "35.7101,139.8105"
stops_to_optimize = ["35.6946,139.7431", "35.7171,139.7714"]

optimized_result = get_optimized_route(start, end, stops_to_optimize)

print("\n--- Directions APIによる最適化ルート計算結果 ---")
print(json.dumps(optimized_result, indent=4, ensure_ascii=False))

