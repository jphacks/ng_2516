import requests
import json
import os

# APIキーを環境変数から取得
API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY") 
if not API_KEY:
    # キーが設定されていない場合はエラーを出す
    raise ValueError("環境変数 'GOOGLE_MAPS_API_KEY' が設定されていません。")
BASE_URL = "https://maps.googleapis.com/maps/api/distancematrix/json"

def get_single_distance_by_coords(origin_coords: str, destination_coords: str) -> dict:
    """
    二点間の推定距離と所要時間を緯度経度で取得する関数

    :param origin_coords: 出発地の緯度経度文字列（例: '35.6586,139.7454'）
    :param destination_coords: 目的地の緯度経度文字列（例: '35.6812,139.7671'）
    :return: 距離と所要時間を含む辞書
    """
    params = {
        "origins": origin_coords,        # <--- 緯度経度を使用
        "destinations": destination_coords,  # <--- 緯度経度を使用
        "key": API_KEY,
        "mode": "driving",
        "language": "ja"
    }

    # 以下、requestsによるAPI呼び出しとJSON解析の処理は変更なし
    try:
        response = requests.get(BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()

        if data["status"] != "OK":
            # ... (エラー処理)
            print(f"APIエラー: {data.get('error_message', 'Unknown error')}")
            return {"status": data["status"]}

        element = data["rows"][0]["elements"][0]
        
        if element["status"] == "OK":
            return {
                "distance_text": element["distance"]["text"],
                "distance_m": element["distance"]["value"],
                "duration_text": element["duration"]["text"],
                "duration_s": element["duration"]["value"],
                "status": "OK"
            }
        else:
            return {"status": element["status"]}

    except requests.exceptions.RequestException as e:
        # ... (エラー処理)
        print(f"リクエストエラーが発生しました: {e}")
        return {"status": "REQUEST_ERROR"}

def calculate_total_distance_with_stops(coords_list: list) -> dict:
    """
    地点のリスト（現在地、経由点、目的地）を順に辿った総移動距離を計算する関数

    :param coords_list: 緯度経度文字列のリスト（例: ['現在地', '経由点1', '経由点2', '目的地']）
    :return: 総距離と総所要時間を含む辞書、またはエラー情報
    """
    total_distance_m = 0  # 総距離（メートル）
    total_duration_s = 0  # 総所要時間（秒）
    
    # 連続する2点間のペアを生成してループ処理
    # 例: [A, B, C, D] -> (A, B), (B, C), (C, D)
    for i in range(len(coords_list) - 1):
        origin = coords_list[i]
        destination = coords_list[i+1]
        
        # 既存の2点間計算関数を呼び出す
        segment_result = get_single_distance_by_coords(origin, destination)
        
        # エラーチェック
        if segment_result.get("status") != "OK":
            return {
                "status": f"ERROR_IN_SEGMENT_{i+1}",
                "error_details": segment_result.get("status", "Unknown Error"),
                "segment": f"{origin} -> {destination}"
            }

        # 各経由点までの距離をプリント
        print("\n--- 緯度経度による二点間距離 ---")
        print(json.dumps(segment_result, indent=4, ensure_ascii=False))
        
        # 結果を加算
        total_distance_m += segment_result["distance_m"]
        total_duration_s += segment_result["duration_s"]

    # 最終結果を整形して返す
    return {
        "status": "OK",
        "total_distance_m": total_distance_m,
        "total_distance_km": round(total_distance_m / 1000, 2), # kmに変換
        "total_duration_s": total_duration_s,
        # 総所要時間は分や時間に変換すると使いやすくなります
    }

# --- 実行例 ---
# 4地点の緯度経度リスト
# A: 東京タワー (35.6586,139.7454)
# B: 靖国神社 (35.6946,139.7431)
# C: 上野動物園 (35.7171,139.7714)
# D: 目的地 - 東京スカイツリー (35.7101,139.8105)
test_coords = [
    "35.6586,139.7454",  # 現在地
    "35.6946,139.7431",  # 経由点1
    "35.7171,139.7714",  # 経由点2
    "35.7234,139.7871",  # 経由点3（例として追加）
    "35.7101,139.8105"   # 目的地
]
total_result = calculate_total_distance_with_stops(test_coords)
print("\n--- 経由点を考慮した総距離計算結果 ---")
print(json.dumps(total_result, indent=4, ensure_ascii=False))

"""
# --- 実行例 ---
# 東京タワー(35.6586,139.7454) から 東京駅(35.6812,139.7671)
result_coord = get_single_distance_by_coords("35.6586,139.7454", "35.6812,139.7671")
print("\n--- 緯度経度による二点間距離 ---")
print(json.dumps(result_coord, indent=4, ensure_ascii=False))
"""

