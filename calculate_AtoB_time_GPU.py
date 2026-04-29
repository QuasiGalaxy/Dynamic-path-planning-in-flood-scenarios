import math
import os
import pandas as pd
import numpy as np
import torch
from tqdm import tqdm
import glob
import re
from xmlrpc.client import MAXINT

# GPU 设备设置
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# 配置路径
dat_folder = r'C:\Users\19170\Desktop\DAT(min)\OUT(50)\DAT'
points_csv = 'C:\\Users\\19170\\Desktop\\DAT(min)\\point.csv'
lines_csv = 'C:\\Users\\19170\\Desktop\\DAT(min)\\line.csv'
output_dir = 'C:\\Users\\19170\\Desktop\\DAT(min)\\50\\0.3lines'

# 确保输出目录存在
os.makedirs(output_dir, exist_ok=True)

def calculate_dis(x1, x2, y1, y2):
    """计算距离 (GPU版本)"""
    return torch.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)

def load_water_data(dat_folder):
    """加载所有时间点的水深数据到GPU张量"""
    # 获取所有.dat文件并按时间排序
    # files = sorted(glob.glob(os.path.join(dat_folder, '*.dat')),
    #                key=lambda x: int(re.search(r'(\d+)', os.path.basename(x)).group(1)))
    files = sorted(
        glob.glob(os.path.join(dat_folder, '*.dat')),
        key=lambda x: int(re.search(r'\d+', os.path.basename(x)).group()) if re.search(r'\d+',
                                                                                       os.path.basename(x)) else 0
    )

    all_data = []

    for file_path in tqdm(files, desc="Loading water data"):
        try:
            data = pd.read_csv(file_path, sep=r'\s+', skiprows=1, header=None)
            if data.empty:
                continue

            # 确保数据是数值类型
            data = data.apply(pd.to_numeric, errors='coerce').dropna()

            # 提取坐标和水深数据
            x = torch.tensor(data.iloc[:, 0].values, dtype=torch.float32, device=device)
            y = torch.tensor(data.iloc[:, 1].values, dtype=torch.float32, device=device)
            z = torch.tensor(data.iloc[:, 2].values, dtype=torch.float32, device=device)
            zb = torch.tensor(data.iloc[:, 3].values, dtype=torch.float32, device=device)
            water_depth = z - zb

            all_data.append(torch.stack((x, y, water_depth), dim=1))
        except Exception as e:
            print(f"Error loading {file_path}: {str(e)}")

    return all_data


def calculate_water_stats_batch(water_data, rects):
    """
    批量计算水深统计信息 (GPU加速)
    参数:
        water_data: 所有时间点的水深数据列表 [num_times]
        rects: 矩形区域张量 [num_rects, 4] (x1, x2, y1, y2)

    返回:
        stats: 形状为 [num_rects, num_times, 4] 的张量
        其中最后一个维度: [mean_depth, total_volume, area, max_depth]
    """
    num_rects = rects.shape[0]
    num_times = len(water_data)

    # 初始化结果张量
    stats = torch.zeros((num_rects, num_times, 4), device=device, dtype=torch.float32)

    # 处理每个时间点
    for time_idx, data in enumerate(water_data):
        x = data[:, 0]
        y = data[:, 1]
        water_depth = data[:, 2]

        # 处理每个矩形区域
        for rect_idx in range(num_rects):
            x1, x2, y1, y2 = rects[rect_idx]

            # 确保坐标顺序正确
            min_x = torch.min(x1, x2)
            max_x = torch.max(x1, x2)
            min_y = torch.min(y1, y2)
            max_y = torch.max(y1, y2)

            # 创建区域掩码
            in_rect = (x >= min_x) & (x <= max_x) & (y >= min_y) & (y <= max_y)
            valid_depth = (water_depth >= 0.05) & (water_depth <= 1.0)
            valid_mask = in_rect & valid_depth

            # 提取有效水深
            valid_depths = water_depth[valid_mask]

            # 计算统计量
            area = valid_mask.sum() * 100  # 面积(m²)
            total_volume = valid_depths.sum() * 100  # 总水量(m³)
            mean_depth = total_volume / area if area > 0 else 0.0  # 平均水深(m)
            max_depth = valid_depths.max() if valid_depths.numel() > 0 else 0.0  # 最大水深(m)

            # 存储结果
            stats[rect_idx, time_idx, 0] = mean_depth
            stats[rect_idx, time_idx, 1] = total_volume
            stats[rect_idx, time_idx, 2] = area
            stats[rect_idx, time_idx, 3] = max_depth

    return stats


def main():
    # 加载点数据
    points_df = pd.read_csv(points_csv)
    points_tensor = torch.tensor(points_df[['placex', 'placey']].values,
                                 dtype=torch.float32, device=device)

    # 加载线数据
    lines_df = pd.read_csv(lines_csv)
    start_ids = torch.tensor(lines_df['node1'].values, dtype=torch.long, device=device)
    end_ids = torch.tensor(lines_df['node2'].values, dtype=torch.long, device=device)
    lengths = torch.tensor(lines_df['length'].values, dtype=torch.float32, device=device)

    # 获取所有线段的起点和终点坐标
    start_points = points_tensor[start_ids]
    end_points = points_tensor[end_ids]

    # 创建矩形区域 (每个线段对应一个矩形)
    rects = torch.stack([
        start_points[:, 0],  # x1
        end_points[:, 0],  # x2
        start_points[:, 1],  # y1
        end_points[:, 1]  # y2
    ], dim=1)  # [num_lines, 4]

    # 加载水深数据
    water_data = load_water_data(dat_folder)

    # 时间点范围 (0-73)
    j_values = torch.arange(0, 74, dtype=torch.long, device=device)

    # 计算水深统计信息
    water_stats = calculate_water_stats_batch(water_data, rects)

    # 提取平均水深和最大水深
    deeps = water_stats[:, :, 0]  # [num_lines, num_times]
    max_deeps = water_stats[:, :, 3]  # [num_lines, num_times]

    # 参数设置
    v0 = 60.0  # km/h
    MAXINT_VAL = 10 ** 9  # 大数表示无法通行

    # 计算速度 (向量化操作)
    v = (v0 / 2) * torch.tanh((-deeps + 15) / 5) + v0 / 2  # km/h

    # 计算时间 (单位转换: km/h → m/s)
    t = lengths.unsqueeze(1) / (v * 1000 / 3600)  # [num_lines, num_times]

    # 处理无法通行的线段
    t[max_deeps >= 0.3] = MAXINT_VAL

    # 将结果保存到CSV（每个时间点一个文件）
    for j_idx, j in enumerate(tqdm(range(0, 74), desc="Saving results")):
        # 复制原始数据
        line_df = lines_df.copy()

        # 添加时间列
        line_df['t'] = t[:, j_idx].cpu().numpy()

        # 保存结果
        output_path = os.path.join(output_dir, f'line_{j}.csv')
        line_df.to_csv(output_path, index=False)

        print(f"Saved time point {j} to {output_path}")


if __name__ == "__main__":
    main()
    print("—————— 处理完成 ——————")