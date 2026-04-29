import math
import os
import pandas as pd
import numpy as np
import torch
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# 全局缓存，避免重复读取文件
FILE_CACHE = {}
DAT_FOLDER = r'C:\Users\19170\Desktop\dat(QIU)\dat'


def preload_file_data():
    """预加载所有文件数据到内存"""
    global FILE_CACHE
    if not FILE_CACHE:
        files = [f for f in os.listdir(DAT_FOLDER) if f.lower().endswith('.dat')]
        for file_name in files:
            file_path = os.path.join(DAT_FOLDER, file_name)
            data = pd.read_csv(file_path, sep=r'\s+', skiprows=1, header=None)
            if data.empty:
                continue
            data = data.apply(pd.to_numeric, errors='coerce')
            FILE_CACHE[file_name] = {
                'x': data.iloc[:, 0].values.astype(np.float32),
                'y': data.iloc[:, 1].values.astype(np.float32),
                'z': data.iloc[:, 2].values.astype(np.float32),
                'zb': data.iloc[:, 3].values.astype(np.float32)
            }
    return FILE_CACHE


def calculate_dis(x1, x2, y1, y2):
    """计算欧几里得距离，向量化版本"""
    return np.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def process_region(file_data, a, b, c, d):
    """处理单个区域的数据"""
    x, y, z, zb = file_data['x'], file_data['y'], file_data['z'], file_data['zb']
    water_depth = z - zb

    # 向量化条件判断
    valid_mask = ((x >= min(a, b)) & (x <= max(a, b)) &
                  (y >= min(c, d)) & (y <= max(c, d)) &
                    (water_depth >= 0.05) & (water_depth <= 1.0))
    valid_depths = water_depth[valid_mask]

    if len(valid_depths) == 0:
        return np.zeros(4, dtype=np.float32)

    area = len(valid_depths) * 100.0
    total_volume = np.sum(valid_depths) * 100.0
    mean_depth = total_volume / area
    max_depth = np.max(valid_depths)

    return np.array([mean_depth, total_volume, area, max_depth], dtype=np.float32)


def water_deep(a, b, c, d):
    """计算水深数据，使用并行处理"""
    file_data_cache = preload_file_data()
    num_files = len(file_data_cache)
    results = np.zeros((num_files, 4), dtype=np.float32)

    # 使用线程池并行处理文件
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count())) as executor:
        futures = {}
        for i, (file_name, data) in enumerate(file_data_cache.items()):
            futures[executor.submit(process_region, data, a, b, c, d)] = i

        for future in as_completed(futures):
            i = futures[future]
            results[i] = future.result()

    return results


def calculate_four_stage_depth(x1, x2, y1, y2, total_t,v):
    """优化后的四段水深计算函数"""
    total_t_original = total_t
    t0 = 300  # 动态路网步长(s)
    v0 = v  # 初速度(km/h)

    # 确定行驶方向
    flag_x = 1 if x1 <= x2 else -1
    flag_y = 1 if y1 <= y2 else -1

    # 预计算四段的距离和区域坐标
    segments = []
    dis_list = []

    # 向量化计算所有段
    i_range = np.arange(4)
    x_starts = x1 + flag_x * i_range * abs(x2 - x1) / 4
    x_ends = x1 + flag_x * (i_range + 1) * abs(x2 - x1) / 4
    y_starts = y1 + flag_y * i_range * abs(y2 - y1) / 4
    y_ends = y1 + flag_y * (i_range + 1) * abs(y2 - y1) / 4

    # 计算所有段的距离
    dis_list = calculate_dis(x_starts, x_ends, y_starts, y_ends)

    # 准备所有区域的坐标
    regions = []
    for i in range(4):
        regions.append((
            min(x_starts[i], x_ends[i]),
            max(x_starts[i], x_ends[i]),
            min(y_starts[i], y_ends[i]),
            max(y_starts[i], y_ends[i])
        ))

    # 并行计算所有区域的水深数据
    time_index = int(total_t / t0)
    stage_results = []

    # 使用线程池并行计算四个区域
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(water_deep, *region) for region in regions]
        for future in as_completed(futures):
            data = future.result()
            stage_results.append(data[time_index] if time_index < len(data) else np.zeros(4))

    # 转换为PyTorch张量
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 使用直接内存转移避免复制
    stage_np = np.array(stage_results, dtype=np.float32)
    dis_np = np.array(dis_list, dtype=np.float32)

    # 使用pinned memory加速GPU传输
    stage_pinned = torch.empty(stage_np.shape, dtype=torch.float32, pin_memory=True)
    dis_pinned = torch.empty(dis_np.shape, dtype=torch.float32, pin_memory=True)

    # 异步复制到pinned memory
    with torch.no_grad():
        stage_pinned.copy_(torch.from_numpy(stage_np), non_blocking=True)
        dis_pinned.copy_(torch.from_numpy(dis_np), non_blocking=True)

    # 移动到GPU
    stage_tensor = stage_pinned.to(device, non_blocking=True)
    dis_tensor = dis_pinned.to(device, non_blocking=True)

    # 确保数据在GPU上完成传输
    torch.cuda.synchronize()

    # 提取平均水深和最大水深
    mean_depth = stage_tensor[:, 0]  # 平均水深
    max_depth = stage_tensor[:, 3]  # 最大水深

    # 检查是否有路段水深超过阈值
    if torch.any(max_depth >= 0.3):
        return (total_t_original,v0)

    # 计算速度 (km/h)
    # 使用更高效的向量化计算
    with torch.no_grad():
        depth_factor = (-mean_depth*100 + 15) / 5
        v = (v0 / 2) * torch.tanh(depth_factor) + v0 / 2

    # 转换为 m/s
    v_ms = v * (10 / 36)
    v2 = v0*(10/36)
    v1 = (v2+v_ms)/2

    # 计算各段时间 (秒)
    t = dis_tensor / v1

    # 累加各段时间
    total_t += torch.sum(t).item()

    return (total_t,v)


# 测试代码
if __name__ == "__main__":
    # # 预热GPU
    # if torch.cuda.is_available():
    #     torch.cuda.init()
    #     torch.zeros(1).cuda()

    start_time = time.time()
    df_points = pd.read_csv('D:\\Science\\DATAP_L\\point.csv')
    source_node = int(2)  # 例如起点的 Id
    target_node = int(3)  # 例如终点的 Id
    x1 = df_points['X'][source_node]
    x2 = df_points['X'][target_node]
    y1 = df_points['Y'][source_node]
    y2 = df_points['Y'][target_node]
    result = calculate_four_stage_depth(x1,x2,y1,y2, 25)
    end_time = time.time()

    print(f"计算结果: {result}")
    print(f"总耗时: {end_time - start_time:.4f}秒")
# if __name__ == "__main__":
#     now = datetime.datetime.now()
#     df_points = pd.read_csv('D:\\Science\\DATAP_L\\point.csv')
#     source_node = int(2)  # 例如起点的 Id
#     target_node = int(3)  # 例如终点的 Id
#     x1 = df_points['placex'][source_node]
#     x2 = df_points['placex'][target_node]
#     y1 = df_points['placey'][source_node]
#     y2 = df_points['placey'][target_node]
#     path = calculate_four_stage_depth(x1,x2,y1,y2,25)
#     print(datetime.datetime.now() - now)