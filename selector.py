import random
from typing import List, Dict, Any

# 経由地オブジェクトの型定義（可読性のため）
StopObject = Dict[str, Any]

def select_random_stops(all_stops: List[StopObject], required_labels: List[str]) -> List[List[StopObject]]:
    """
    指定されたラベルを持つ経由地から、ランダムな3地点のセットを4組選んで返す関数。

    Args:
        all_stops: 全ての経由地情報（lat, lon, labelなどを含む辞書のリスト）。
        required_labels: 選択したい地点が持つべきラベルのリスト（例: ["公園", "観光"]）。

    Returns:
        選ばれた経由地のセットのリスト。各セットは3つの経由地オブジェクトを含む。
        例: [[{stop1}, {stop2}, {stop3}], [...], [...], [...]]
    """

    # 1. ラベルに合致する経由地を抽出
    filtered_stops = []
    for stop in all_stops:
        # stop['label'] が required_labels のいずれかに含まれているか確認
        # 'label' は単一の文字列であると仮定します。
        if stop.get('label') in required_labels:
            filtered_stops.append(stop)

    # 2. 抽出された経由地が十分な数あるかチェック
    if len(filtered_stops) < 3:
        # 3地点選ぶのにデータが足りない場合は、空のリストまたはエラーを返します
        print(f"警告: 選択可能な経由地が {len(filtered_stops)} しかありません。")
        return []

    # 3. ランダムなセットを4回生成
    selected_sets = []
    
    # 選択するセットの数
    NUM_SETS = 4 
    # 各セットの地点数
    STOPS_PER_SET = 3 

    for _ in range(NUM_SETS):
        # random.sample() を使い、重複なく3地点をランダムに選ぶ
        # filtered_stops の要素数が3未満の場合はここでエラーになるため、事前にチェック済み
        try:
            random_selection = random.sample(filtered_stops, STOPS_PER_SET)
            selected_sets.append(random_selection)
        except ValueError:
            # 非常にまれですが、random.sample() が失敗した場合
            print("エラー: ランダムサンプリングに失敗しました。")
            break

    return selected_sets

# ----------------------------------------------------
# --- 実行例（テスト） ---
# ----------------------------------------------------

# テストデータ (JSON形式の入力例をPythonの辞書リストで表現)
test_stops_data = [
    {"lat": "35.6586", "lon": "139.7454", "name": "芝公園", "label": "公園", "time": "300"},
    {"lat": "35.6812", "lon": "139.7671", "name": "皇居", "label": "観光", "time": "600"},
    {"lat": "35.6946", "lon": "139.7431", "name": "靖国神社", "label": "観光", "time": "120"},
    {"lat": "35.7171", "lon": "139.7714", "name": "上野公園", "label": "公園", "time": "300"},
    {"lat": "35.7101", "lon": "139.8105", "name": "浅草寺", "label": "観光", "time": "450"},
    {"lat": "35.7000", "lon": "139.7000", "name": "別の場所", "label": "その他", "time": "100"} # ラベル不一致
]

# 選択したいラベル
test_labels = ["公園", "観光"]

# 関数実行
selected_sets = select_random_stops(test_stops_data, test_labels)

# 結果の表示
if selected_sets:
    print(f"\n--- {len(selected_sets)} 組のランダムな経由地セット ---")
    for i, stop_set in enumerate(selected_sets):
        names = [stop['name'] for stop in stop_set]
        print(f"セット {i+1}: {names}")
else:
    print("\n条件に合う経由地が見つからなかったか、数が不足しています。")