import pandas as pd
from matplotlib import pyplot as plt
import networkx as nx
import torch
import Dijkstra_time
import four_stage_depth_GPU

# 1. 读取 CSV 文件、
# 假设文件位于当前工作目录下，如不在则请使用绝对路径
points_df = pd.read_csv('D:\\Science\\DATAP_L\\point.csv')  # 包含 'ID', 'X', 'Y'
lines_df = pd.read_csv('D:\\Science\\DATAP_L\\line.csv')  # 包含 'StartIDX', 'StartIDY', 'EndIDX', 'EndIDY', 'length'
# 2. 创建一个空的无向图（如果数据代表有向关系，可以使用 nx.DiGraph()）
G = nx.Graph()
# 3. 将点数据添加到图中，并构建坐标到点ID的映射字典
coord_to_id = {}
for idx, row in points_df.iterrows():
    # 将X和Y转换为Python float，构成坐标元组
    coord = (float(row['placex']), float(row['placey']))
    point_id = int(row['Id'])
    # 保存坐标与点ID的映射
    coord_to_id[coord] = point_id
    # 添加节点，节点键使用点ID，同时保存位置信息
    G.add_node(point_id, pos=coord)
for idx, row in lines_df.iterrows():

    start_coord = (float(row['startx']), float(row['starty']))
    end_coord = (float(row['endx']), float(row['endy']))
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
    # 行驶时间
    time = row['t']

    # 添加边，边的属性包括线段长度
    G.add_edge(start_id, end_id, length=length)
nx.draw(G, with_labels=True, node_color='lightblue',node_size=500, font_weight='bold')
plt.show()

def dynamic(start_node, end_node):
    # 转换为PyTorch张量
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    total_t = 7200 # 行驶时刻s,时刻/步长 = 用哪个表进行Dijkstra
    total_t_original = total_t
    t0 = 300  # 时间步长s
    v0 = 60  # km/h
    # points_df = pd.read_csv('D:\\Science\\DATAP_L\\point.csv')  # 包含 'ID', 'X', 'Y'
    # lines_df = pd.read_csv('D:\\Science\\DATAP_L\\line(Original).csv')  # 包含 'StartIDX', 'StartIDY', 'EndIDX', 'EndIDY', 'length'
    # start_node = 59 #起始点
    # end_node = 4    #终点
    path = []       #最短路径
    path_time = []  #纪录通过每段路的时间
    remove_edge = (0,0) #需要删除的边

    while start_node != end_node:
        #临时存储中途得路径
        tmp_path = Dijkstra_time.Dijkstra(start_node, end_node, remove_edge, int(total_t / t0))
        print(tmp_path)
        for i in range(len(tmp_path)):
            #判断是否已经到达终点
            if tmp_path[i] == end_node:
                start_node = end_node
                path.append(tmp_path[i])
                print("已到达终点")
                break
            #判断是否更换路网参数
            tmp_dat = int(total_t/t0)
            x1 = points_df['placex'][tmp_path[i]]
            x2 = points_df['placex'][tmp_path[i+1]]
            y1 = points_df['placey'][tmp_path[i]]
            y2 = points_df['placey'][tmp_path[i+1]]
            t = total_t
            total_t_v = four_stage_depth_GPU.calculate_four_stage_depth(x1, x2, y1, y2, total_t,v0)
            total_t = total_t_v[0]
            v0 = total_t_v[1]
            #如果经过路段的过程中发现前方有最大水深大于30的话 就将下一点从路网中删除，终止循环 回溯RE-Dijkstra
            if total_t == t:
                remove_edge = (tmp_path[i], tmp_path[i+1])
                n = len(tmp_path)
                for j in range(n):
                    if n >= 2 & G.degree(tmp_path[n-(j+1)]) < 2 :
                        remove_edge = (tmp_path[n-(j+2)], tmp_path[n-(j+1)])
                        tmp_path.pop()
                        remove_time = path_time.pop()
                        total_t -= remove_time
                    else :
                        start_node = tmp_path[n-(j+1)]
                        break
            # 将点加入到shortespath中,经过每段的时间也加入到path_time中
            path.append(tmp_path[i])
            path_time.append(total_t - t)
            #若超过了行驶的时间步长 则更换路网 终止循环，RE-Dijkstra,并更新起始点
            if int(total_t / t0) > tmp_dat:
                start_node = tmp_path[i+1]
                break
    print(path,path_time,len(path),len(path_time))
    print(total_t)
    # print(f"总耗时: {end_time - start_time:.4f}秒")
    # Dijkstra_time.draw_road(G,path)
    return path,total_t-total_t_original

if __name__ == "__main__":
    dynamic(4, 30)