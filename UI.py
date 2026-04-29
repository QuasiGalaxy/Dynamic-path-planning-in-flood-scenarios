import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
import time
import Dijkstra_dynamic

points_df = pd.read_csv('D:\\Science\\DATAP_L\\point.csv')  # 包含 'ID', 'X', 'Y'
lines_df = pd.read_csv('D:\\Science\\DATAP_L\\line.csv')  # 包含 'StartIDX', 'StartIDY', 'EndIDX', 'EndIDY', 'length'
class PathVisualizationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("最优路径可视化系统")
        self.root.geometry("1200x800")
        self.root.configure(bg="#1a2a6c")

        # 创建模拟数据
        self.create_sample_data()

        # 初始化状态
        self.selected_start = None
        self.selected_end = None
        self.path = []
        self.path_length = 0
        self.path_time = 0

        # 创建UI
        self.create_widgets()

        # 绘制初始图形
        self.draw_graph()

    def create_sample_data(self):
        """创建模拟数据"""
        # 生成节点数据
        # num_nodes = 30
        self.nodes = []
        for idx, row in points_df.iterrows():
            self.nodes.append({"id": int(row['Id']), "x":float(row['X']), "y": float(row['Y'])})
        # for i in range(num_nodes):
        #     x = random.uniform(0, 100)
        #     y = random.uniform(0, 100)
        #     self.nodes.append({"id": i + 1, "x": x, "y": y})

        # 生成边数据
        self.edges = []
        for idx, row in lines_df.iterrows():
            start_point = (float(row['startx']), float(row['starty']))
            end_point = (float(row['endx']), float(row['endy']))
            self.edges.append({
                "source": float(row['node1']),
                "target": float(row['node2']),
                "length": float(row['length']),
            })
        # for i in range(num_nodes - 1):
        #     for j in range(i + 1, min(i + 4, num_nodes)):
        #         if random.random() > 0.3:  # 70%的概率创建连接
        #             length = random.uniform(20, 100)
        #             time_val = random.uniform(1, 10)
        #             self.edges.append({
        #                 "source": i + 1,
        #                 "target": j + 1,
        #                 "length": round(length, 1),
        #                 "time": round(time_val, 1)
        #             })

    def create_widgets(self):
        """创建UI组件"""
        # 标题
        title_frame = tk.Frame(self.root, bg="#1a2a6c")
        title_frame.pack(fill=tk.X, padx=20, pady=10)

        title = tk.Label(
            title_frame,
            text="城市洪涝迷宫“最优解”可视化系统",
            font=("Arial", 24, "bold"),
            fg="white",
            bg="#1a2a6c"
        )
        title.pack(pady=10)

        subtitle = tk.Label(
            title_frame,
            text="选择起点和终点，系统将计算并显示最短路径",
            font=("Arial", 12),
            fg="#cccccc",
            bg="#1a2a6c"
        )
        subtitle.pack(pady=(0, 10))

        # 主内容区
        main_frame = tk.Frame(self.root, bg="#2a4d69")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        # 控制面板
        control_frame = tk.Frame(main_frame, bg="white", bd=2, relief=tk.RIDGE)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 20), pady=20)
        control_frame.pack_propagate(False)
        control_frame.configure(width=300)

        # 控制面板标题
        panel_title = tk.Label(
            control_frame,
            text="控制面板",
            font=("Arial", 16, "bold"),
            bg="#4d9de0",
            fg="white",
            pady=10
        )
        panel_title.pack(fill=tk.X)

        # 选择点区域
        selection_frame = tk.Frame(control_frame, bg="#f0f0f0", padx=15, pady=15)
        selection_frame.pack(fill=tk.X, padx=10, pady=15)

        select_title = tk.Label(
            selection_frame,
            text="选择点",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            anchor="w"
        )
        select_title.pack(fill=tk.X, pady=(0, 10))

        # 起点显示
        start_frame = tk.Frame(selection_frame, bg="#f0f0f0")
        start_frame.pack(fill=tk.X, pady=5)
        tk.Label(start_frame, text="起点:", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(side=tk.LEFT)
        self.start_var = tk.StringVar(value="未选择")
        tk.Label(start_frame, textvariable=self.start_var, font=("Arial", 10), bg="#f0f0f0", fg="#4d9de0").pack(
            side=tk.RIGHT)

        # 终点显示
        end_frame = tk.Frame(selection_frame, bg="#f0f0f0")
        end_frame.pack(fill=tk.X, pady=5)
        tk.Label(end_frame, text="终点:", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(side=tk.LEFT)
        self.end_var = tk.StringVar(value="未选择")
        tk.Label(end_frame, textvariable=self.end_var, font=("Arial", 10), bg="#f0f0f0", fg="#4d9de0").pack(
            side=tk.RIGHT)

        # 按钮区域
        btn_frame = tk.Frame(control_frame, bg="white", padx=10, pady=10)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        self.calc_btn = tk.Button(
            btn_frame,
            text="计算最短路径",
            font=("Arial", 12),
            bg="#4d9de0",
            fg="white",
            state=tk.DISABLED,
            command=self.calculate_path,
            width=15,
            pady=8
        )
        self.calc_btn.pack(pady=5)

        tk.Button(
            btn_frame,
            text="重置选择",
            font=("Arial", 12),
            bg="#e63946",
            fg="white",
            command=self.reset_selection,
            width=15,
            pady=8
        ).pack(pady=5)

        # 路径信息
        info_frame = tk.Frame(control_frame, bg="#f0f0f0", padx=15, pady=15)
        info_frame.pack(fill=tk.X, padx=10, pady=15)

        info_title = tk.Label(
            info_frame,
            text="路径信息",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            anchor="w"
        )
        info_title.pack(fill=tk.X, pady=(0, 10))

        # 路径长度
        length_frame = tk.Frame(info_frame, bg="#f0f0f0")
        length_frame.pack(fill=tk.X, pady=5)
        tk.Label(length_frame, text="路径长度:", font=("Arial", 10), bg="#f0f0f0").pack(side=tk.LEFT)
        self.length_var = tk.StringVar(value="-")
        tk.Label(length_frame, textvariable=self.length_var, font=("Arial", 10), bg="#f0f0f0", fg="#4d9de0").pack(
            side=tk.RIGHT)

        # 路径时间
        time_frame = tk.Frame(info_frame, bg="#f0f0f0")
        time_frame.pack(fill=tk.X, pady=5)
        tk.Label(time_frame, text="路径时间:", font=("Arial", 10), bg="#f0f0f0").pack(side=tk.LEFT)
        self.time_var = tk.StringVar(value="-")
        tk.Label(time_frame, textvariable=self.time_var, font=("Arial", 10), bg="#f0f0f0", fg="#4d9de0").pack(
            side=tk.RIGHT)

        # 节点数量
        node_frame = tk.Frame(info_frame, bg="#f0f0f0")
        node_frame.pack(fill=tk.X, pady=5)
        tk.Label(node_frame, text="经过节点数:", font=("Arial", 10), bg="#f0f0f0").pack(side=tk.LEFT)
        self.node_var = tk.StringVar(value="-")
        tk.Label(node_frame, textvariable=self.node_var, font=("Arial", 10), bg="#f0f0f0", fg="#4d9de0").pack(
            side=tk.RIGHT)

        # 图例
        legend_frame = tk.Frame(control_frame, bg="white", padx=15, pady=15)
        legend_frame.pack(fill=tk.X, padx=10, pady=15)

        legend_title = tk.Label(
            legend_frame,
            text="图例",
            font=("Arial", 12, "bold"),
            bg="white",
            anchor="w"
        )
        legend_title.pack(fill=tk.X, pady=(0, 10))

        # 图例项
        colors = [
            ("普通节点", "#4d9de0"),
            ("起点", "#2a9d8f"),
            ("终点", "#e63946"),
            ("路径节点", "#ff9e00")
        ]

        for text, color in colors:
            frame = tk.Frame(legend_frame, bg="white")
            frame.pack(fill=tk.X, pady=3)
            tk.Canvas(frame, width=20, height=20, bg=color, bd=0, highlightthickness=0).pack(side=tk.LEFT, padx=(0, 10))
            tk.Label(frame, text=text, font=("Arial", 10), bg="white").pack(side=tk.LEFT)

        # 可视化区域
        vis_frame = tk.Frame(main_frame, bg="#f5f5f5")
        vis_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(0, 0), pady=20)

        # Matplotlib图形区域
        self.fig, self.ax = plt.subplots(figsize=(8, 6), facecolor='#f5f5f5')
        self.ax.set_facecolor('#f5f5f5')

        self.canvas = FigureCanvasTkAgg(self.fig, master=vis_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # 状态栏
        status_frame = tk.Frame(self.root, bg="#2a4d69", height=30)
        status_frame.pack(fill=tk.X, padx=20, pady=(0, 10))

        tk.Label(
            status_frame,
            text=f"节点数量: {len(self.nodes)}",
            font=("Arial", 10),
            fg="white",
            bg="#2a4d69"
        ).pack(side=tk.LEFT, padx=10)

        tk.Label(
            status_frame,
            text=f"边数量: {len(self.edges)}",
            font=("Arial", 10),
            fg="white",
            bg="#2a4d69"
        ).pack(side=tk.LEFT, padx=10)

        self.status_var = tk.StringVar(value="状态: 就绪")
        tk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("Arial", 10),
            fg="white",
            bg="#2a4d69"
        ).pack(side=tk.RIGHT, padx=10)

        # 操作指南
        guide_frame = tk.Frame(self.root, bg="#2a4d69")
        guide_frame.pack(fill=tk.X, padx=20, pady=(0, 10))

        tk.Label(
            guide_frame,
            text="操作指南: 点击节点选择起点，再次点击另一个节点选择终点，然后点击'计算最短路径'按钮",
            font=("Arial", 10),
            fg="#cccccc",
            bg="#2a4d69"
        ).pack(pady=5)

    def draw_graph(self):
        """绘制网络图"""
        self.ax.clear()

        # 绘制边
        for edge in self.edges:
            source = next(node for node in self.nodes if node["id"] == edge["source"])
            target = next(node for node in self.nodes if node["id"] == edge["target"])

            # 检查边是否在路径中
            in_path = False
            if self.path:
                for i in range(len(self.path) - 1):
                    if (self.path[i] == edge["source"] and self.path[i + 1] == edge["target"]) or \
                            (self.path[i] == edge["target"] and self.path[i + 1] == edge["source"]):
                        in_path = True
                        break

            color = "#ff9e00" if in_path else "#aaaaaa"
            linewidth = 3 if in_path else 1.5
            linestyle = '-' if in_path else '--'

            self.ax.plot(
                [source["x"], target["x"]],
                [source["y"], target["y"]],
                color=color,
                linewidth=linewidth,
                linestyle=linestyle,
                alpha=0.7
            )

        # 绘制节点
        for node in self.nodes:
            # 确定节点颜色
            if node["id"] == self.selected_start:
                color = "#2a9d8f"  # 起点绿色
            elif node["id"] == self.selected_end:
                color = "#e63946"  # 终点红色
            elif node["id"] in self.path:
                color = "#ff9e00"  # 路径橙色
            else:
                color = "#4d9de0"  # 普通蓝色

            self.ax.plot(
                node["x"],
                node["y"],
                'o',
                markersize=10,
                markeredgecolor='white',
                markeredgewidth=1.5,
                color=color
            )

            # 添加节点标签
            self.ax.text(
                node["x"],
                node["y"] + 3,
                str(node["id"]),
                fontsize=8,
                ha='center',
                va='bottom',
                color='white',
                bbox=dict(facecolor='black', alpha=0.5, boxstyle='round,pad=0.2')
            )

        # 设置图形属性
        self.ax.set_title("网络图", fontsize=14)
        self.ax.grid(True, linestyle='--', alpha=0.3)
        self.ax.set_xlim(0, 5000)
        self.ax.set_ylim(0, 7000)

        self.canvas.draw()
        print(f"节点坐标范围: X({min(n['x'] for n in self.nodes)}-{max(n['x'] for n in self.nodes)}), "
              f"Y({min(n['y'] for n in self.nodes)}-{max(n['y'] for n in self.nodes)})")
        # 关键修复：每次重绘后重新绑定点击事件
        self.fig.canvas.mpl_connect('button_press_event', self.on_click)

    def on_click(self, event):
        print(f"点击位置: ({event.xdata}, {event.ydata})")  # 调试输出
        """处理图形点击事件"""
        if event.inaxes != self.ax:
            return

        # 查找点击的节点
        x, y = event.xdata, event.ydata
        for node in self.nodes:
            dx = node["x"] - x
            dy = node["y"] - y
            distance = (dx ** 2 + dy ** 2) ** 0.5

            if distance < 50:  # 点击在节点范围内
                self.select_node(node["id"])
                break

    def select_node(self, node_id):
        """选择节点作为起点或终点"""
        if self.selected_start is None:
            # 选择起点
            self.selected_start = node_id
            self.start_var.set(f"节点 {node_id}")
            self.end_var.set("未选择")
            self.calc_btn.config(state=tk.DISABLED)
            self.status_var.set("状态: 起点已选择，请选择终点")
        elif self.selected_end is None and node_id != self.selected_start:
            # 选择终点
            self.selected_end = node_id
            self.end_var.set(f"节点 {node_id}")
            self.calc_btn.config(state=tk.NORMAL)
            self.status_var.set("状态: 起点终点已选择，可以计算路径")

        self.draw_graph()

    def calculate_path(self):
        """计算最短路径（模拟）"""
        if self.selected_start is None or self.selected_end is None:
            return

        self.status_var.set("状态: 计算中...")
        self.calc_btn.config(state=tk.DISABLED)
        self.root.update()

        # 模拟计算延迟
        time.sleep(0.5)

        # 简化的路径查找算法
        self.find = self.find_path(self.selected_start, self.selected_end)
        self.path = self.find[0]
        print(f"<UNK>: {self.path}")
        self.time = self.find[1]
        print(f"<UNK>: {self.time}")


        if self.path:
            # 计算路径长度和时间
            self.path_length = 0
            self.path_time = 0
            for i in range(len(self.path) - 1):
                source = self.path[i]
                target = self.path[i + 1]

                # 查找对应的边
                for edge in self.edges:
                    if (edge["source"] == source and edge["target"] == target) or \
                            (edge["source"] == target and edge["target"] == source):
                        self.path_length += edge["length"]
                        break

            # 更新UI
            self.length_var.set(f"{self.path_length:.1f} 米")
            self.time_var.set(f"{self.time:.1f} 秒")
            self.node_var.set(f"{len(self.path)} 个节点")
            self.status_var.set("状态: 路径已显示")
        else:
            messagebox.showinfo("提示", "未找到路径！")
            self.status_var.set("状态: 路径未找到")

        self.draw_graph()

    def find_path(self, start, end):
        """简化的路径查找算法（模拟Dijkstra）"""
        # 创建图结构
        # graph = {}
        # for node in self.nodes:
        #     graph[node["id"]] = []
        #
        # for edge in self.edges:
        #     graph[edge["source"]].append(edge["target"])
        #     graph[edge["target"]].append(edge["source"])
        return Dijkstra_dynamic.dynamic(start, end)
        # BFS查找路径
        # queue = [[start]]
        # visited = set()
        #
        # while queue:
        #     path = queue.pop(0)
        #     node = path[-1]
        #
        #     if node == end:
        #         return path
        #
        #     if node not in visited:
        #         visited.add(node)
        #
        #         for neighbor in graph[node]:
        #             new_path = list(path)
        #             new_path.append(neighbor)
        #             queue.append(new_path)

        # return None

    def reset_selection(self):
        """重置选择"""
        self.selected_start = None
        self.selected_end = None
        self.path = []
        self.path_length = 0
        self.path_time = 0

        self.start_var.set("未选择")
        self.end_var.set("未选择")
        self.length_var.set("-")
        self.time_var.set("-")
        self.node_var.set("-")
        self.calc_btn.config(state=tk.DISABLED)
        self.status_var.set("状态: 已重置")

        self.draw_graph()


if __name__ == "__main__":
    root = tk.Tk()
    app = PathVisualizationApp(root)

    # 绑定点击事件
    # app.fig.canvas.mpl_connect('button_press_event', app.on_click)

    root.mainloop()