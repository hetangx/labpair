import cv2
import numpy as np
from color_converter import rgb_to_lab
from typing import List, Tuple, Dict

class Point:
    def __init__(self, x: int, y: int, label: str, lab_value: np.ndarray):
        self.x = x
        self.y = y
        self.label = label
        self.lab_value = lab_value  # LAB值 [L, a, b]
        self.id = 0  # 点的编号

class ImageAnalyzer:
    def __init__(self):
        self.points: List[Point] = []
        self.next_point_id = 1
        self.image = None

    def load_image(self, image_path: str):
        """加载图片"""
        self.image = cv2.imread(image_path)
        if self.image is None:
            raise ValueError(f"无法加载图片: {image_path}")
        # OpenCV使用BGR格式，转换为RGB格式以便处理
        self.image = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
        self.points = []  # 清空之前的点
        self.next_point_id = 1

    def add_point(self, x: int, y: int) -> Point:
        """在指定位置添加点并获取LAB值"""
        if self.image is None:
            raise ValueError("请先加载图片")
        
        # 确保坐标在图片范围内
        h, w = self.image.shape[:2]
        x = max(0, min(x, w - 1))
        y = max(0, min(y, h - 1))
        
        # 获取该点的RGB值
        rgb_value = self.image[y, x]
        
        # 转换为LAB值
        lab_value = rgb_to_lab(rgb_value)
        
        # 创建点对象
        point = Point(x, y, f"{self.next_point_id}", lab_value)
        point.id = self.next_point_id
        
        # 添加到点列表
        self.points.append(point)
        self.next_point_id += 1
        
        return point

    def remove_point(self, point_id: int) -> bool:
        """移除指定ID的点"""
        for i, point in enumerate(self.points):
            if point.id == point_id:
                del self.points[i]
                return True
        return False

    def get_point(self, point_id: int) -> Point:
        """获取指定ID的点"""
        for point in self.points:
            if point.id == point_id:
                return point
        return None

    def get_all_points(self) -> List[Point]:
        """获取所有点"""
        return self.points

    def clear_points(self):
        """清空所有点"""
        self.points = []
        self.next_point_id = 1

    def get_image_size(self) -> Tuple[int, int]:
        """获取图片尺寸"""
        if self.image is None:
            return (0, 0)
        h, w = self.image.shape[:2]
        return (w, h)