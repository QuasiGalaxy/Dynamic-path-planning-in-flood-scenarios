import math
import os
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
import networkx as nx

# 1. 读取 CSV 文件
points_df = pd.read_csv('D:\\Science\\DATAP_L\\point.csv')  # 包含 'ID', 'X', 'Y'
lines_df = pd.read_csv('C:\\Users\\19170\\Desktop\\dat(QIU)\\dat\\50\\lines\\line_15.csv')  # 包含 'StartIDX', 'StartIDY', 'EndIDX', 'EndIDY', 'length'

# 2. 创建一个空的无向图
G = nx.Graph()

# 3. 将点数据添加到图中，并构建坐标到点ID的映射字典
coord_to_id = {}
for idx, row in points_df.iterrows():
    # 将X和Y转换为Python float，构成坐标元组
    coord = (float(row['X']), float(row['Y']))
    point_id = int(row['Id'])
    # 保存坐标与点ID的映射
    coord_to_id[coord] = point_id
    # 添加节点，节点键使用点ID，同时保存位置信息
    G.add_node(point_id, pos=coord)

# 4. 添加边
for idx, row in lines_df.iterrows():
    # 读取线段起点和终点坐标，并转换为浮点型元组
    start_coord = (float(row['StartIDX']), float(row['StartIDY']))
    end_coord = (float(row['EndIDX']), float(row['EndIDY']))

    # 检查起点和终点在点数据中是否存在
    if start_coord not in coord_to_id:
        print(f"警告: 起点坐标 {start_coord} 在点数据中未找到！")
        continue
    if end_coord not in coord_to_id:
        print(f"警告: 终点坐标 {end_coord} 在点数据中未找到！")
        continue

    # 获取对应的点ID
    start_id = coord_to_id[start_coord]
    end_id = coord_to_id[end_coord]
    # 线段长度
    length = row['length']

    # 添加边，边的属性包括线段长度
    G.add_edge(start_id, end_id, length=length)

# 5. 使用实际地理坐标绘制图形
pos = nx.get_node_attributes(G, 'pos')

plt.figure(figsize=(16, 12))
nx.draw_networkx_edges(G, pos, width=0.5, alpha=0.7, edge_color='gray')
nx.draw_networkx_nodes(G, pos, node_size=10, node_color='blue', alpha=0.8)

# 可选：添加一些重要节点的标签
degrees = dict(G.degree())
if degrees:
    threshold = np.percentile(list(degrees.values()), 90)  # 只标记度最高的10%节点
    high_degree_nodes = [n for n, d in degrees.items() if d > threshold]
    labels = {n: n for n in high_degree_nodes}
    nx.draw_networkx_labels(G, pos, labels, font_size=8)

# plt.axis('equal')
# plt.title("路网结构图 (使用实际地理坐标)")
# plt.tight_layout()
# plt.show()


# 设定起点和终点（请根据实际数据设置正确的点Id）
source_node = int(4)   # 例如起点的 Id
target_node = int(79)   # 例如终点的 Id
print(G.nodes())

try:
    # 使用 Dijkstra 算法计算最短路径，'length' 属性作为边权重
    shortest_path = nx.dijkstra_path(G, source=source_node, target=target_node, weight='length')
    # 计算最短路径的总长度
    shortest_path_length = nx.dijkstra_path_length(G, source=source_node, target=target_node, weight='length')
    print("从", source_node, "到", target_node, "的最短路径：", shortest_path)
    print("最短路径总长度：", shortest_path_length)
except nx.NetworkXNoPath:
    print(f"从 {source_node} 到 {target_node} 无可达路径。")
    shortest_path = None

# ----------------------- 6. 可视化图形 -----------------------
# 获取所有节点的位置信息（存储在节点属性 'pos' 中）
pos = nx.get_node_attributes(G, 'pos')

# 设置画布大小，单位为英寸
plt.figure(figsize=(12, 8))

# 绘制图中所有节点和边
nx.draw(G, pos, with_labels=True, node_color='lightblue', node_size=50,
        font_size=5, edge_color='gray', width=2)
# 5. 使用实际地理坐标绘制图形
# pos = nx.get_node_attributes(G, 'pos')
#
# plt.figure(figsize=(16, 12))
# nx.draw_networkx_edges(G, pos, width=0.5, alpha=0.7, edge_color='gray')
# nx.draw_networkx_nodes(G, pos, node_size=10, node_color='blue', alpha=0.8)

# 可选：添加一些重要节点的标签
# degrees = dict(G.degree())
# if degrees:
#     threshold = np.percentile(list(degrees.values()), 90)  # 只标记度最高的10%节点
#     high_degree_nodes = [n for n, d in degrees.items() if d > threshold]
#     labels = {n: n for n in high_degree_nodes}
#     nx.draw_networkx_labels(G, pos, labels, font_size=8)
# 如果存在最短路径，则高亮显示该路径的边（红色，较粗）
if shortest_path:
    path_edges = list(zip(shortest_path, shortest_path[1:]))
    nx.draw_networkx_edges(G, pos, edgelist=path_edges, edge_color='red', width=3)

# 绘制边标签，显示边（线段）的长度
edge_labels = nx.get_edge_attributes(G, 'length')
# nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=10, font_color='black')

# 设置图表标题，调整标题字体大小
plt.title("基于 ArcGIS CSV 数据的最短路径规划（Dijkstra 算法）", fontsize=16)

# 关闭坐标轴显示
plt.axis('off')

# 显示图形


# 设置画布大小为12x8英寸

#绘制边标签显示线段长度
# edge_labels = nx.get_edge_attributes(G, 'length')
# nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)
plt.title("基于CSV数据构建的网络图")
plt.show()