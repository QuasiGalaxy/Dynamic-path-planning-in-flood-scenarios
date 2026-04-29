# -*- coding: utf-8 -*-
import arcpy
import os

# 路径设置（请根据实际路径修改）
points_fc = r"D:\ScientificResearch\QQY\point_to_line\point.shp"
lines_fc  = r"D:\ScientificResearch\QQY\point_to_line\line.shp"

# 字段名称（请根据实际字段名调整）
pt_id_field = "Id"
line_node1 = "node1_id"
line_node2 = "node2_id"

# Step 1: 构建点坐标到点ID的映射字典
coord_to_id = {}

print ("正在读取点数据...")
with arcpy.da.SearchCursor(points_fc, ['SHAPE@XY', pt_id_field]) as cursor:
    for row in cursor:
        xy = row[0]
        pid = row[1]
        if xy is not None:
            key = (round(xy[0], 6), round(xy[1], 6))  # 保留6位小数避免误差
            coord_to_id[key] = pid
        else:
            arcpy.AddWarning("发现空几何点，已跳过")

print ("点映射构建完成，共计 %d 个点。" % len(coord_to_id))

# Step 2: 检查线图层是否有需要的字段，没有就添加
field_names = [f.name for f in arcpy.ListFields(lines_fc)]
if line_node1 not in field_names:
    arcpy.AddField_management(lines_fc, line_node1, "LONG")
if line_node2 not in field_names:
    arcpy.AddField_management(lines_fc, line_node2, "LONG")

# Step 3: 遍历每条线，提取起止点并匹配点ID
print ("开始处理线图层...")
count = 0
fail_count = 0

with arcpy.da.UpdateCursor(lines_fc, ['SHAPE@', line_node1, line_node2]) as cursor:
    for row in cursor:
        if geom is None or geom.firstPoint is None or geom.lastPoint is None:
            arcpy.AddWarning("空几何或空端点，已跳过")
            continue
        geom = row[0]
        if geom is None:
            arcpy.AddWarning("发现空几何线段，跳过")
            continue

        start = (round(geom.firstPoint.X, 6), round(geom.firstPoint.Y, 6))
        end   = (round(geom.lastPoint.X, 6),  round(geom.lastPoint.Y, 6))

        start_id = coord_to_id.get(start)
        end_id   = coord_to_id.get(end)

        if start_id is None or end_id is None:
            fail_count += 1
            if start_id is None:
                arcpy.AddWarning("未匹配起点坐标：%s" % str(start))
            if end_id is None:
                arcpy.AddWarning("未匹配终点坐标：%s" % str(end))
            continue

        row[1] = start_id
        row[2] = end_id
        cursor.updateRow(row)
        count += 1

print ("处理完成。成功更新 %d 条线，失败 %d 条线。" % (count, fail_count))
