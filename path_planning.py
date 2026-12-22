import cv2
import numpy as np
import matplotlib.pyplot as plt
from queue import PriorityQueue

# 解决Matplotlib中文显示问题
plt.rcParams['font.sans-serif'] = ['SimHei']  # 指定默认字体
plt.rcParams['axes.unicode_minus'] = False  # 解决保存图像时负号'-'显示为方块的问题

class PathPlanning:
    def __init__(self, image_path):
        self.image_path = image_path
        self.image = None
        self.grid = None
        self.start = None
        self.end = None
        self.path = None
        self.grid_size = None
    
    def read_and_analyze_image(self):
        # 读取图片
        self.image = cv2.imread(self.image_path)
        if self.image is None:
            raise Exception("无法读取图片")
        
        # 转换为RGB格式
        self.image = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
        
        # 获取图像尺寸
        self.grid_size = (self.image.shape[1], self.image.shape[0])
        
        print(f"图像尺寸: {self.grid_size}")
    
    def preprocess_and_rasterize(self):
        # 创建栅格地图
        height, width, _ = self.image.shape
        self.grid = np.zeros((height, width), dtype=int)
        
        # 定义颜色阈值
        black_threshold = 50  # 黑色线条阈值
        red_threshold = 100   # 红色拱门阈值
        green_threshold = 80 # 绿色阈值（用于识别绿色线条和拱门）
        white_threshold = 200 # 白色区域阈值
        
        # 遍历图像像素
        green_points = []
        for y in range(height):
            for x in range(width):
                r, g, b = self.image[y, x]
                
                # 检测黑色线条（障碍物）
                if r < black_threshold and g < black_threshold and b < black_threshold:
                    self.grid[y, x] = 1  # 1表示障碍物
                # 检测红色拱门（障碍物）
                elif r > red_threshold and g < red_threshold and b < red_threshold:
                    self.grid[y, x] = 1  # 1表示障碍物
                # 检测绿色（障碍物）
                elif g > green_threshold and r < g and b < g:
                    # 收集所有绿色像素点
                    green_points.append((x, y))
                    # 将所有绿色都标记为障碍物
                    self.grid[y, x] = 1  # 1表示障碍物
                # 检测白色区域（可通行）
                elif r > white_threshold and g > white_threshold and b > white_threshold:
                    self.grid[y, x] = 0  # 0表示可通行
                # 其他区域默认标记为障碍物
                else:
                    self.grid[y, x] = 1  # 1表示障碍物
        
        # 确定起点和终点
        if len(green_points) >= 2:
            # 分析绿色点的分布，找到两个绿色拱门区域
            # 首先按y坐标排序，找到上下两个绿色拱门
            green_points.sort(key=lambda p: p[1])
            
            # 找到第一个绿色拱门区域（上方）
            upper_green = []
            lower_green = []
            
            # 简单的区域分割，基于y坐标的中位数
            mid_y = sorted([p[1] for p in green_points])[len(green_points) // 2]
            
            for p in green_points:
                if p[1] < mid_y:
                    upper_green.append(p)
                else:
                    lower_green.append(p)
            
            # 计算每个区域的中心点
            def get_center(points):
                if not points:
                    return None
                x = sum(p[0] for p in points) // len(points)
                y = sum(p[1] for p in points) // len(points)
                return (x, y)
            
            upper_center = get_center(upper_green)
            lower_center = get_center(lower_green)
            
            if upper_center and lower_center:
                # 上方的绿色拱门为起点，下方的为终点
                # 从绿色拱门区域向迷宫内部寻找可通行的位置
                def find_valid_position(x, y):
                    # 从绿色拱门位置向迷宫内部搜索
                    # 优先搜索下方和上方，因为迷宫是垂直方向的
                    directions = [(0, 1), (0, -1), (-1, 0), (1, 0),
                                  (-1, 1), (-1, -1), (1, 1), (1, -1)]
                    
                    # 搜索不同距离
                    max_distance = 30
                    for d in range(1, max_distance):
                        for dx, dy in directions:
                            nx, ny = x + dx * d, y + dy * d
                            if 0 <= nx < width and 0 <= ny < height and self.grid[ny, nx] == 0:
                                return (nx, ny)
                    # 如果周围都没有可通行区域，返回原位置
                    return (x, y)
                
                # 找到起点和终点的可通行位置
                self.start = find_valid_position(*upper_center)
                self.end = find_valid_position(*lower_center)
                
                print(f"起点: {self.start}")
                print(f"终点: {self.end}")
            else:
                raise Exception("无法计算绿色拱门的中心点")
        else:
            raise Exception("未找到足够的绿色拱门")
    
    def astar_algorithm(self):
        if self.grid is None or self.start is None or self.end is None:
            raise Exception("请先进行图像预处理")
        
        height, width = self.grid.shape
        
        # 定义移动方向（上、下、左、右、四个对角线）
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1),
                      (-1, -1), (-1, 1), (1, -1), (1, 1)]
        
        # 初始化代价矩阵
        g_cost = np.full((height, width), float('inf'))
        f_cost = np.full((height, width), float('inf'))
        
        # 起点的代价为0
        start_x, start_y = self.start
        g_cost[start_y, start_x] = 0
        f_cost[start_y, start_x] = self.heuristic(self.start, self.end)
        
        # 优先级队列
        open_set = PriorityQueue()
        open_set.put((f_cost[start_y, start_x], start_x, start_y))
        
        # 父节点记录
        came_from = {}
        
        while not open_set.empty():
            # 获取当前节点
            current_f, current_x, current_y = open_set.get()
            
            # 到达终点
            if (current_x, current_y) == self.end:
                self.path = self.reconstruct_path(came_from, (current_x, current_y))
                return True
            
            # 遍历相邻节点
            for dx, dy in directions:
                neighbor_x = current_x + dx
                neighbor_y = current_y + dy
                
                # 检查边界
                if 0 <= neighbor_x < width and 0 <= neighbor_y < height:
                    # 检查是否是障碍物
                    if self.grid[neighbor_y, neighbor_x] == 1:
                        continue
                    
                    # 计算新的代价
                    new_g = g_cost[current_y, current_x] + 1
                    if dx != 0 and dy != 0:
                        new_g += 0.4  # 对角线移动代价稍高
                    
                    # 如果找到更优的路径
                    if new_g < g_cost[neighbor_y, neighbor_x]:
                        came_from[(neighbor_x, neighbor_y)] = (current_x, current_y)
                        g_cost[neighbor_y, neighbor_x] = new_g
                        f_cost[neighbor_y, neighbor_x] = new_g + self.heuristic((neighbor_x, neighbor_y), self.end)
                        open_set.put((f_cost[neighbor_y, neighbor_x], neighbor_x, neighbor_y))
        
        return False  # 未找到路径
    
    def heuristic(self, point1, point2):
        # 使用曼哈顿距离作为启发函数
        return abs(point1[0] - point2[0]) + abs(point1[1] - point2[1])
    
    def reconstruct_path(self, came_from, current):
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
    
    def visualize(self, save_path='path_result.png'):
        if self.grid is None:
            raise Exception("请先进行图像预处理")
        
        # 创建可视化图像
        height, width = self.grid.shape
        visualization = np.ones((height, width, 3), dtype=np.uint8) * 255
        
        # 标记障碍物
        visualization[self.grid == 1] = [128, 128, 128]  # 灰色
        
        # 标记起点和终点
        if self.start:
            start_x, start_y = self.start
            visualization[start_y, start_x] = [0, 255, 0]  # 绿色
        if self.end:
            end_x, end_y = self.end
            visualization[end_y, end_x] = [255, 0, 0]  # 红色
        
        # 标记路径
        if self.path:
            for x, y in self.path:
                visualization[y, x] = [0, 0, 255]  # 蓝色
        
        # 调整图像大小以便显示
        max_size = 800
        if max(width, height) > max_size:
            scale = max_size / max(width, height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            visualization = cv2.resize(visualization, (new_width, new_height))
        
        # 保存结果
        cv2.imwrite(save_path, cv2.cvtColor(visualization, cv2.COLOR_RGB2BGR))
        print(f"结果已保存到: {save_path}")
        
        # 显示结果
        plt.figure(figsize=(10, 10))
        plt.imshow(visualization)
        plt.title('路径规划结果')
        plt.axis('off')
        plt.show()

if __name__ == "__main__":
    # 路径规划实例
    planner = PathPlanning('Reference/ref.png')
    
    # 读取和分析图像
    planner.read_and_analyze_image()
    
    # 预处理和栅格化
    planner.preprocess_and_rasterize()
    
    # 执行A*算法
    if planner.astar_algorithm():
        print(f"找到路径，长度: {len(planner.path)}")
    else:
        print("未找到路径")
    
    # 可视化结果
    planner.visualize()
