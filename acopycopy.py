import streamlit as st
import osmnx as ox
import networkx as nx
from streamlit_folium import st_folium
import folium

st.set_page_config(page_title="地下優先徒歩ナビ", layout="wide")
st.title("🚶‍♀️ 地下を優先して通る徒歩ルート探索")

st.write("👇 地図上で2回クリックしてください（1回目＝出発地、2回目＝目的地）")

# 初期中心（名古屋駅付近）
center = [35.170915, 136.881537]
m = folium.Map(location=center, zoom_start=15)

# Streamlit地図コンポーネント
clicked_data = st_folium(m, height=600, width=900)
clicks = clicked_data.get("last_clicked", None)

# 状態保持
if "points" not in st.session_state:
    st.session_state.points = []

# クリック座標を記録
if clicks:
    lat, lon = clicks["lat"], clicks["lng"]
    if len(st.session_state.points) < 2:
        st.session_state.points.append((lat, lon))

# 出発地と目的地を表示
if len(st.session_state.points) == 1:
    st.success(f"出発地を設定しました: {st.session_state.points[0]}")
elif len(st.session_state.points) == 2:
    st.success(f"出発地: {st.session_state.points[0]} → 目的地: {st.session_state.points[1]}")

# リセットボタン
if st.button("リセット"):
    st.session_state.points = []
    st.rerun()

# ======= 経路探索処理 =======
if len(st.session_state.points) == 2:
    origin, destination = st.session_state.points

    with st.spinner("ルートを探索中...（数秒かかる場合があります）"):
        # 歩行ネットワークを取得
        G = ox.graph_from_point(origin, dist=3000, network_type="walk", simplify=True, retain_all=True,
                                custom_filter='["highway"~"footway|path|pedestrian|corridor|steps"]')

        def is_underground(edge):
            return (
                edge.get("tunnel") == "yes"
                or str(edge.get("layer")) == "-1"
                or edge.get("covered") == "yes"
                or edge.get("indoor") == "yes"
                or edge.get("highway") == "corridor"
            )

        for u, v, k, data in G.edges(keys=True, data=True):
            length = data.get("length", 1.0)
            if is_underground(data):
                data["cost"] = length * 0.3
                data["underground"] = True
            else:
                data["cost"] = length * 3.0
                data["underground"] = False

        orig_n = ox.distance.nearest_nodes(G, X=origin[1], Y=origin[0])
        dest_n = ox.distance.nearest_nodes(G, X=destination[1], Y=destination[0])

        try:
            route = nx.shortest_path(G, orig_n, dest_n, weight="cost")
        except nx.NetworkXNoPath:
            route = nx.shortest_path(G, orig_n, dest_n, weight="length")

        # 結果地図を作成
        m2 = folium.Map(location=origin, zoom_start=15)
        for u, v in zip(route[:-1], route[1:]):
            edge_data = list(G.get_edge_data(u, v).values())[0]
            color = "blue" if edge_data.get("underground") else "red"
            points = [(G.nodes[u]["y"], G.nodes[u]["x"]), (G.nodes[v]["y"], G.nodes[v]["x"])]
            folium.PolyLine(points, color=color, weight=6, opacity=0.8).add_to(m2)

        folium.Marker(location=origin, tooltip="出発地", icon=folium.Icon(color="green")).add_to(m2)
        folium.Marker(location=destination, tooltip="目的地", icon=folium.Icon(color="red")).add_to(m2)

    st.success("✅ 地下優先ルートを表示しました！（青=地下/屋内, 赤=地上）")
    st_folium(m2, height=600, width=900)
