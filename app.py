from flask import Flask, request, jsonify
import json
import os
import re 
# 1. 既存の関数をインポート（ファイル名はあなたがまとめたものに合わせる）
from calc_dist import calculate_total_distance_with_stops
from selector import List,Dict,Any
from typing import List, Dict, Any # ← ★この行を追加★


def parse_time_range(time_str: str) -> List[int]:
    """ '600秒～1,800秒' のような文字列から [下限(秒), 上限(秒)] のリストを抽出する """
    # カンマを削除し、数字と「～」とハイフン以外を削除
    cleaned = re.sub(r'[^\d～\-]', '', time_str.replace(',', '')) 
    numbers = re.findall(r'\d+', cleaned)
    # 値が一つしかなければ、その値を下限・上限として扱う
    if len(numbers) == 1:
        return [int(numbers[0]), int(numbers[0])]
    return [int(n) for n in numbers[:2]] # 最大2つ（下限と上限）を返す

# APIキーを環境変数から取得
API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY") 
if not API_KEY:
    # キーが設定されていない場合はエラーを出す
    raise ValueError("環境変数 'GOOGLE_MAPS_API_KEY' が設定されていません。")
# Directions APIのベースURLも定義しておきます
DIRECTIONS_BASE_URL = "https://maps.googleapis.com/maps/api/directions/json"

FIXED_START_COORD = "35.6586,139.7454"  # 東京タワー
FIXED_END_COORD = "35.7101,139.8105"    # 東京スカイツリー

app = Flask(__name__)

# /api/calc_distance というURLでアクセスできるエンドポイントを定義
@app.route('/api/calc_distance', methods=['POST'])
def calculate_distance():
    # 1. JSONデータの取得とエラーチェック
    try:
        data = request.json
        if not data:
            return jsonify({"status": "ERROR", "message": "No JSON data provided"}), 400
            
        # UIから受け取るのは 'stops' (オブジェクトのリスト) のみ
        stop_objects = data.get('stops') 
        
        # 'stops' がリストとして存在するかチェック
        if not isinstance(stop_objects, list):
            return jsonify({"status": "ERROR", "message": "Invalid or missing 'stops' list"}), 400

    except Exception as e:
        # JSON解析エラーなどの処理
        return jsonify({"status": "ERROR", "message": f"Data parsing error: {str(e)}"}), 400

    # 2. 距離計算関数に渡すためのカンマ区切り座標リストを組み立て
    all_coords = []
    total_stop_time_min_s = 0  # 滞在時間の下限の合計（秒）
    total_stop_time_max_s = 0  # 滞在時間の上限の合計（秒）
    # 2.1. 固定の出発地を追加
    all_coords.append(FIXED_START_COORD) 
    
    # 2.2. UIから受け取ったオブジェクトリストを処理
    for stop in stop_objects:
        try:
            # 各オブジェクトから緯度と経度の値を取得し、カンマ区切り文字列に結合
            lat = stop['lat']
            lon = stop['lon']
            coord_string = f"{lat},{lon}"
            all_coords.append(coord_string)

            # 滞在時間('time')の取得と合計への加算 (総時間計算用)
            # 'time'は秒単位で送られてくることを想定 (intに変換)
            time_range_str = stop.get('time', '0') # キーがなければ '0' を使う
            parsed_times = parse_time_range(time_range_str)
            if len(parsed_times) >= 2:
                # 範囲がある場合（例: [600, 1800]）
                total_stop_time_min_s += parsed_times[0]
                total_stop_time_max_s += parsed_times[1]
            elif len(parsed_times) == 1:
                # 単一の値の場合（例: [600]）
                total_stop_time_min_s += parsed_times[0]
                total_stop_time_max_s += parsed_times[0]
            # else: 0秒として処理される
        except KeyError:
            # lat または lon キーがない場合のエラー
            return jsonify({"status": "ERROR", "message": "Each stop object must contain 'lat' and 'lon'"}), 400
        except ValueError:
            # 'time' の値が数値に変換できない場合のエラー
            return jsonify({"status": "ERROR", "message": "Stop 'time' must be a valid integer"}), 400
    
    # 2.3. 固定の目的地を最後に追加
    all_coords.append(FIXED_END_COORD)
    
    # 3. 距離計算の実行
    if len(all_coords) < 2:
         return jsonify({"status": "ERROR", "message": "Internal error: Not enough coordinates"}), 500
         
    # APIキーの存在チェック
    if not os.environ.get("GOOGLE_MAPS_API_KEY"):
        return jsonify({"status": "ERROR", "message": "API key not configured on server (Environment Variable missing)"}), 500

    # 距離計算関数を呼び出し
    result = calculate_total_distance_with_stops(all_coords) 
    
    # 4. 結果の返却
    if result.get("status") == "OK":
        # 距離計算で得られた移動時間（移動時間は固定値として扱います）
        total_movement_time_s = result['total_duration_s']
        
        # 下限時間 = 移動時間 + 滞在時間の下限合計
        final_total_duration_min_s = total_movement_time_s + total_stop_time_min_s
        
        # 上限時間 = 移動時間 + 滞在時間の上限合計
        final_total_duration_max_s = total_movement_time_s + total_stop_time_max_s
        
        # 最終結果の total_duration_s を「下限～上限」の文字列形式で上書き
        result['total_duration_s'] = f"{final_total_duration_min_s}～{final_total_duration_max_s}秒"
        
        # 下限/上限の整数値も追加で返す（UI側で使いやすいため）
        if 'total_duration_min_s' in result: del result['total_duration_min_s']
        if 'total_duration_max_s' in result: del result['total_duration_max_s']
        return jsonify(result), 200
    else:
        # 計算中のGoogle APIエラーなど
        return jsonify(result), 500

if __name__ == '__main__':
    # 開発用サーバーを起動
    # Webチームにアクセス権限があるように、ホストを '0.0.0.0' に設定する場合があります
    # 開発環境に合わせてポート番号を調整してください (例: port=5000)
    print("Flaskサーバーを起動中...")
    app.run(host='127.0.0.1', port=5000, debug=True)

