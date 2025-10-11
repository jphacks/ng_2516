import osmnx as ox
import networkx as nx
import folium

# ======= 出発地・目的地を設定（例: 名古屋駅 → 栄） =======
origin = (35.170915, 136.881537)
destination = (35.170694, 136.908588)

# ======= 歩行者ネットワーク取得 =======
# custom_filter で corridor（屋内通路）も含める
G = ox.graph_from_point(
    origin,
    dist=3000,                  # 半径3km
    network_type="walk",        # 徒歩で通行可能な道だけ
    simplify=True,
    retain_all=True,
    custom_filter='["highway"~"footway|path|pedestrian|corridor|steps"]'
)

# ======= 地下判定関数 =======
def is_underground(edge):
    return (
        edge.get("tunnel") == "yes" or
        str(edge.get("layer")) == "-1" or
        edge.get("covered") == "yes" or
        edge.get("indoor") == "yes" or
        edge.get("highway") == "corridor"
    )

# ======= コストを設定（地下優遇） =======
for u, v, k, data in G.edges(keys=True, data=True):
    length = data.get("length", 1.0)
    if is_underground(data):
        data["cost"] = length * 0.3   # 地下ならコスト軽い
        data["underground"] = True
    else:
        data["cost"] = length * 3.0   # 地上はコスト重い
        data["underground"] = False

# ======= 出発地と目的地に最も近いノードを取得 =======
orig = ox.distance.nearest_nodes(G, X=origin[1], Y=origin[0])
dest = ox.distance.nearest_nodes(G, X=destination[1], Y=destination[0])

# ======= 地下優先ルート探索 =======
try:
    route = nx.shortest_path(G, orig, dest, weight="cost")
except nx.NetworkXNoPath:
    route = nx.shortest_path(G, orig, dest, weight="length")

# ======= 地図に描画 =======
m = folium.Map(location=origin, zoom_start=15)
for u, v in zip(route[:-1], route[1:]):
    edge_data = list(G.get_edge_data(u, v).values())[0]
    color = "blue" if edge_data.get("underground") else "red"
    points = [(G.nodes[u]["y"], G.nodes[u]["x"]), (G.nodes[v]["y"], G.nodes[v]["x"])]
    folium.PolyLine(points, color=color, weight=6, opacity=0.8).add_to(m)

folium.Marker(location=origin, tooltip="出発地").add_to(m)
folium.Marker(location=destination, tooltip="目的地").add_to(m)

m.save("walk_underground_route.html")
print("✅ 地図を保存しました → walk_underground_route.html")
