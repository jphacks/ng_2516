# underground_pref_route.py
# Python 3.9+ 推奨
import osmnx as ox
import networkx as nx
from shapely.geometry import Point, box

# ====== ★★ 入力：出発地・目的地（lat, lon）を設定 ★★ ======
origin = (35.170915, 136.881537)       # 例: 名古屋駅
destination = (35.170694, 136.908588)  # 例: 栄（久屋大通付近）

# 取得範囲の余白（緯度経度の度数）。都市内なら 0.01 ~ 0.02 程度で十分
PAD = 0.02

# 地下優先の強さ（係数）：数値が小さいほど“その道が選ばれやすい”
UNDERGROUND_FACTOR = 0.30   # 地下/屋内の距離に掛ける係数（ご褒美）
SURFACE_FACTOR     = 3.00   # 地上の距離に掛ける係数（罰則）

# --------- 1) ネットワーク取得（Overpass） ---------
# 出発地と目的地を含むBBox（少し余白を足す）
min_lat = min(origin[0], destination[0]) - PAD
max_lat = max(origin[0], destination[0]) + PAD
min_lon = min(origin[1], destination[1]) - PAD
max_lon = max(origin[1], destination[1]) + PAD

# 歩行者用に加え、屋内マッピングで使われる "highway=corridor" も拾う
custom_filter = (
    '["highway"~"footway|pedestrian|path|steps|corridor"]'
)

# retain_all=True で分断グラフも落とさない（後で最短経路が見つかりやすい）
G = ox.graph_from_bbox(
    north=max_lat, south=min_lat, east=max_lon, west=min_lon,
    network_type="walk", simplify=True, retain_all=True,
    custom_filter=custom_filter
)

# --------- 2) 地下/屋内判定 & 重み付け ---------
def is_underground_or_indoor(edge_data: dict) -> bool:
    """
    地下・屋内を示唆する OSM タグを総合的にチェック。
    必要に応じて条件を増やしてください。
    """
    tunnel  = edge_data.get("tunnel")
    layer   = edge_data.get("layer")
    covered = edge_data.get("covered")
    indoor  = edge_data.get("indoor")
    # highway=corridor は屋内通路のことが多い
    highway = edge_data.get("highway")

    if tunnel == "yes":
        return True
    if str(layer) == "-1":
        return True
    if covered == "yes":
        return True
    if indoor == "yes":
        return True
    if highway == "corridor":
        return True
    return False

# エッジにコスト付与
for u, v, k, data in G.edges(keys=True, data=True):
    length = data.get("length", 1.0)  # メートル
    if is_underground_or_indoor(data):
        data["cost"] = length * UNDERGROUND_FACTOR
        data["is_underground_pref"] = True
    else:
        data["cost"] = length * SURFACE_FACTOR
        data["is_underground_pref"] = False

# --------- 3) 最近傍ノードを取り、コスト最短路を探索 ---------
orig_n = ox.distance.nearest_nodes(G, X=origin[1], Y=origin[0])
dest_n = ox.distance.nearest_nodes(G, X=destination[1], Y=destination[0])

# 最短路（“cost”重み）を計算
try:
    route = nx.shortest_path(G, orig_n, dest_n, weight="cost")
except nx.NetworkXNoPath:
    # もし繋がっていない場合は、単純に“距離”最短で再トライ
    route = nx.shortest_path(G, orig_n, dest_n, weight="length")

# --------- 4) 地図に描画（Folium） ---------
# 地下区間を色分けしたい場合：ルートを一つずつ足す
import folium
from shapely.geometry import LineString

# 中心
center_lat = (origin[0] + destination[0]) / 2
center_lon = (origin[1] + destination[1]) / 2
m = folium.Map(location=[center_lat, center_lon], zoom_start=15, tiles="OpenStreetMap")

# ルートの可視化：エッジごとに描画（地下/地上で線の太さや透明度を変える）
for u, v in zip(route[:-1], route[1:]):
    # 複数並列エッジがある場合の先頭を採用
    data = min(G.get_edge_data(u, v).values(), key=lambda d: d.get("cost", d.get("length", 1.0)))
    points = [(G.nodes[u]["y"], G.nodes[u]["x"]), (G.nodes[v]["y"], G.nodes[v]["x"])]

    if data.get("is_underground_pref", False):
        folium.PolyLine(points, weight=8, opacity=0.9).add_to(m)  # 地下：太め
    else:
        folium.PolyLine(points, weight=4, opacity=0.5).add_to(m)  # 地上：細め/半透明

# 出発地・目的地マーカー
folium.Marker(location=[origin[0], origin[1]], tooltip="出発地").add_to(m)
folium.Marker(location=[destination[0], destination[1]], tooltip="目的地").add_to(m)

m.save("underground_pref_route.html")
print("✅ 地図を保存しました → underground_pref_route.html")
