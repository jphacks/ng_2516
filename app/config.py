# 固定: 名古屋→栄
NAGOYA = {"lat": 35.170915, "lon": 136.881537, "name": "名古屋"}
SAKAE  = {"lat": 35.170915, "lon": 136.908619, "name": "栄"}

import requests
import os 
import re 
import json
import random
from typing import List, Dict, Any, Union
from .data.a import ALL_STOPS_LIST # ← ★この行を追加★

import math

def haversine_distance(lat1, lon1, lat2, lon2):
    """ハーバサインで2点間の距離(km)を返す"""
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

# ----------------------------------------------------
# --- 設定 ---
# ----------------------------------------------------

# FIXED_START_COORD, FIXED_END_COORD は関数内で定義するため、ここでは省略
# data は外部ファイルからインポートされる想定（テスト実行部で代替）

# ----------------------------------------------------
# 💡 補助関数 1: 時間範囲をパースする関数
# ----------------------------------------------------
def parse_time_range(time_str: str) -> List[int]:
    """ '600秒～1,800秒' のような文字列から [下限(秒), 上限(秒)] のリストを抽出する """
    cleaned = re.sub(r'[^\d～\-]', '', time_str.replace(',', '')) 
    numbers = re.findall(r'\d+', cleaned)
    if len(numbers) == 1:
        return [int(numbers[0]), int(numbers[0])]
    return [int(n) for n in numbers[:2]] 


# ----------------------------------------------------
# 💡 補助関数 2: 2点間の距離と時間を計算する関数
# ----------------------------------------------------
def get_single_distance_by_coords(origin_coords: str, destination_coords: str) -> Dict[str, Union[str, int]]:
    """ 2点間の移動距離と所要時間（秒）を計算する (Distance Matrix API使用) """
    API_KEY = "AIzaSyAntLkiJ_chwbfLeMWeVkz2Qrb9R4z_J3U" #os.environ.get("GOOGLE_MAPS_API_KEY") # 環境変数からキーを取得
    BASE_URL = "https://maps.googleapis.com/maps/api/distancematrix/json"

    if not API_KEY:
        return {"status": "API_KEY_ERROR", "message": "API Key is missing."}

    params = {
        "origins": origin_coords,
        "destinations": destination_coords,
        "key": API_KEY,
        "mode": "driving",
        "language": "ja"
    }

    try:
        response = requests.get(BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()

        if data["status"] != "OK":
            return {"status": data["status"], "message": "Google API returned non-OK status."}

        element = data["rows"][0]["elements"][0]
        
        if element["status"] == "OK":
            return {
                "distance_m": element["distance"]["value"],
                "duration_s": element["duration"]["value"],
                "status": "OK"
            }
        else:
            return {"status": element["status"], "message": f"Segment error: {element['status']}"}

    except Exception as e:
        return {"status": "REQUEST_ERROR", "message": str(e)}


# ----------------------------------------------------
# 💡 補助関数 3: 全区間の距離と時間を合計する関数
# ----------------------------------------------------
def calculate_total_distance_with_stops(coords_list: list) -> Dict[str, Union[str, int]]:
    """ 地点のリストを順に辿った総移動距離と時間を計算する """
    total_distance_m = 0
    total_duration_s = 0
    
    for i in range(len(coords_list) - 1):
        origin = coords_list[i]
        destination = coords_list[i+1]
        
        segment_result = get_single_distance_by_coords(origin, destination)
        
        if segment_result.get("status") != "OK":
            return {
                "status": f"SEGMENT_ERROR ({segment_result.get('status', 'Unknown Error')})",
                "segment": f"{origin} -> {destination}",
                "message": segment_result.get('message', 'Calculation failed for segment.')
            }
        
        total_distance_m += segment_result["distance_m"]
        total_duration_s += segment_result["duration_s"]

    return {
        "status": "OK",
        "total_distance_m": total_distance_m,
        "total_duration_s": total_duration_s,
    }

# ----------------------------------------------------
# 💡 補助関数 4: 経由地をランダムに選ぶ関数
# ----------------------------------------------------
def select_random_stops(all_stops: List[Dict[str, Any]], required_labels: List[str]) -> List[List[Dict[str, Any]]]:
    """ 指定されたラベルを持つ経由地から、ランダムな3地点のセットを4組選んで返す """
    filtered_stops = [stop for stop in all_stops if stop.get('label') in required_labels]

    NUM_SETS = 4 
    STOPS_PER_SET = 3 

    if len(filtered_stops) < STOPS_PER_SET:
        return []

    selected_sets = []
    for _ in range(NUM_SETS):
        try:
            random_selection = random.sample(filtered_stops, STOPS_PER_SET)
            selected_sets.append(random_selection)
        except ValueError:
            break
            
    return selected_sets


# ----------------------------------------------------
# 🎯 メイン関数: route_main
# ----------------------------------------------------

def route_main(request_data: Dict[str, Any], all_available_stops: List[Dict[str, Any]]) -> Dict[str, Union[str, List[Dict[str, Any]]]]:
    """
    経由地選択から距離計算までを実行し、結果のリストを返す単一のメイン関数。
    """
    
    # --- 固定値 ---
    FIXED_START_COORD = "35.170915,136.881537"  # 名古屋駅付近
    FIXED_END_COORD   = "35.170915,136.908619"  # 栄
    
    # 1. 入力データの取得とバリデーション
    required_labels = request_data.get('required_labels', [])
    
    if not isinstance(required_labels, list) or not all_available_stops:
        return {"status": "ERROR", "message": "Invalid input data or missing stops list."}


    # 2. 経由地の選択
    selected_stop_sets = select_random_stops(all_available_stops, required_labels) 
    
    if not selected_stop_sets:
        return {"status": "NO_STOPS_FOUND", "message": "条件に合う経由地が見つからなかったか、数が不足しています。"}

    
    final_results = []
    
    # 3. 各旅程セットに対して距離計算と時間計算を実行
    for stop_set in selected_stop_sets:
        
        all_coords = []
        total_stop_time_min_s = 0
        total_stop_time_max_s = 0
        # 3. 各旅程セットに対して距離計算と時間計算を実行
     
        # --- 💡 名古屋からの距離順にソート ---
        try:
            stop_set = sorted(
                stop_set,
                key=lambda s: haversine_distance(
                    float(NAGOYA["lat"]),
                    float(NAGOYA["lon"]),
                    float(s["lat"]),
                    float(s["lon"]),
                )
            )
        except Exception as e:
            print(f"[警告] 経由地ソート失敗: {e}")

     


        
        # 3.1. 座標リストの組み立てと滞在時間の加算
        all_coords.append(FIXED_START_COORD) 
        
        for stop in stop_set:
            try:
                all_coords.append(f"{stop['lat']},{stop['lon']}")
                
                time_range_str = stop.get('time', '0秒～0秒')
                parsed_times = parse_time_range(time_range_str)
                
                total_stop_time_min_s += parsed_times[0]
                total_stop_time_max_s += parsed_times[1]

            except KeyError as e:
                return {"status": "DATA_ERROR", "message": f"Stop object missing key: {str(e)}", "stops": stop_set}

        
        all_coords.append(FIXED_END_COORD)
        
        # 3.2. 距離計算の実行
        result = calculate_total_distance_with_stops(all_coords) 
        
        # 3.3. 結果の整形と追加
        if result.get("status") == "OK":
            total_movement_time_s = result['total_duration_s']
            
            # 総時間（範囲）の計算
            final_total_duration_min_s = total_movement_time_s + total_stop_time_min_s
            final_total_duration_max_s = total_movement_time_s + total_stop_time_max_s
            
            # 最終結果JSONを構築
            final_result_item = {
                "status": "OK",
                "stops": stop_set, 
                "total_distance_m": result['total_distance_m'],
                "total_distance_km": round(result['total_distance_m'] / 1000, 2),
                "total_duration_s": f"{final_total_duration_min_s}秒～{final_total_duration_max_s}秒"
            }
            final_results.append(final_result_item)

        else:
             final_results.append({"status": "CALCULATION_FAILED", "details": result, "stops": stop_set})

    
    # 4. 全ての結果をリストとして返却
    if final_results:
        return {"status": "OK", "results": final_results}
    else:
        return {"status": "ERROR", "message": "No successful routes could be calculated."}


# ----------------------------------------------------
# --- テスト実行部 ---
# ----------------------------------------------------

# ★ダミーデータ（外部ファイル data.a からインポートされる想定）★
DUMMY_ALL_STOPS_DATA = [
    {"lat": "35.6586", "lon": "139.7454", "name": "芝公園", "label": "公園", "time": "300秒～600秒" },
    {"lat": "35.6812", "lon": "139.7671", "name": "皇居", "label": "観光", "time": "600秒～1800秒" },
    {"lat": "35.6946", "lon": "139.7431", "name": "靖国神社", "label": "観光", "time": "120秒～300秒" },
    {"lat": "35.7171", "lon": "139.7714", "name": "上野公園", "label": "公園", "time": "300秒～900秒" },
    {"lat": "35.7101", "lon": "139.8105", "name": "浅草寺", "label": "観光", "time": "450秒～1000秒" },
    {"lat": "35.7000", "lon": "139.7000", "name": "代々木公園", "label": "公園", "time": "100秒～200秒" }
]

if __name__ == '__main__':
    # ⚠️ 実行前に環境変数 GOOGLE_MAPS_API_KEY を設定してください！
    
    test_request_data = {
        # 旅程の選択条件としてラベルを指定
        "required_labels": ["癒し＆フォトスポット系", "町並み＆人情スポット系"] 
    }
    print("--- 最終旅程計画関数実行中 ---")
    try:
        # ★データは、インポートした ALL_STOPS_LIST を使用★
        final_plan = route_main(test_request_data, ALL_STOPS_LIST) 
        print(json.dumps(final_plan, indent=4, ensure_ascii=False))
    except ValueError as e:
        print(f"致命的なエラー: {e}")