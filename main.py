import sys
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QFileDialog, 
                               QScrollArea, QGroupBox, QGridLayout, QTextEdit, 
                               QSplitter)
from PySide6.QtGui import QPixmap, QPainter, QPen, QBrush, QImage
from PySide6.QtCore import Qt, QPoint
import cv2
import numpy as np
from image_analyzer import ImageAnalyzer, Point
from color_converter import get_adjustment_suggestions


class ImageViewer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.analyzer = ImageAnalyzer()
        self.pixmap = None
        self.scale_factor = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.dragging = False
        self.last_mouse_pos = QPoint()
        self.show_points = True
        self.selected_point_id = None
        self.point_radius = 8

    def load_image(self, image_path):
        """加载图片"""
        self.analyzer.load_image(image_path)
        self.update_pixmap()
        self.update()

    def update_pixmap(self):
        """更新图片显示"""
        if self.analyzer.image is not None:
            # 转换为QImage
            height, width, channel = self.analyzer.image.shape
            bytes_per_line = 3 * width
            q_image = QImage(self.analyzer.image.data, width, height, bytes_per_line, QImage.Format_RGB888)
            self.pixmap = QPixmap.fromImage(q_image)
            # 重置缩放和平移
            self.scale_factor = 1.0
            self.offset_x = 0
            self.offset_y = 0

    def paintEvent(self, event):
        """绘制事件"""
        if self.pixmap is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 绘制图片
        scaled_pixmap = self.pixmap.scaled(
            int(self.pixmap.width() * self.scale_factor),
            int(self.pixmap.height() * self.scale_factor),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        draw_x = self.offset_x
        draw_y = self.offset_y
        
        painter.drawPixmap(draw_x, draw_y, scaled_pixmap)

        # 绘制点
        if self.show_points:
            for point in self.analyzer.get_all_points():
                screen_x = int(draw_x + point.x * self.scale_factor)
                screen_y = int(draw_y + point.y * self.scale_factor)
                
                # 根据是否选中设置颜色
                if point.id == self.selected_point_id:
                    painter.setPen(QPen(Qt.red, 2))
                    painter.setBrush(QBrush(Qt.red))
                else:
                    painter.setPen(QPen(Qt.yellow, 2))
                    painter.setBrush(QBrush(Qt.yellow))
                
                # 绘制圆点
                painter.drawEllipse(
                    screen_x - self.point_radius,
                    screen_y - self.point_radius,
                    self.point_radius * 2,
                    self.point_radius * 2
                )
                
                # 绘制标签
                painter.setPen(QPen(Qt.white, 1))
                painter.drawText(
                    screen_x - self.point_radius,
                    screen_y - self.point_radius - 5,
                    f"{point.id}"
                )

    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton and self.pixmap is not None:
            # 将鼠标位置转换为图片坐标
            img_x = int((event.position().x() - self.offset_x) / self.scale_factor)
            img_y = int((event.position().y() - self.offset_y) / self.scale_factor)
            
            # 检查是否点击了某个点
            clicked_point = None
            for point in self.analyzer.get_all_points():
                screen_x = int(self.offset_x + point.x * self.scale_factor)
                screen_y = int(self.offset_y + point.y * self.scale_factor)
                distance = ((event.position().x() - screen_x)**2 + (event.position().y() - screen_y)**2)**0.5
                
                if distance <= self.point_radius:
                    clicked_point = point
                    break
            
            if clicked_point:
                # 如果点击了点，则选中它
                self.selected_point_id = clicked_point.id
                self.update()
                self.parent().on_point_selected(clicked_point)
            else:
                # 否则添加新点
                new_point = self.analyzer.add_point(img_x, img_y)
                self.selected_point_id = new_point.id
                self.update()
                self.parent().on_point_added(new_point)
        elif event.button() == Qt.RightButton:
            # 右键拖拽
            self.dragging = True
            self.last_mouse_pos = event.position().toPoint()

    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.dragging:
            delta_x = event.position().x() - self.last_mouse_pos.x()
            delta_y = event.position().y() - self.last_mouse_pos.y()
            
            self.offset_x += delta_x
            self.offset_y += delta_y
            
            self.last_mouse_pos = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.RightButton:
            self.dragging = False

    def wheelEvent(self, event):
        """鼠标滚轮事件用于缩放"""
        if self.pixmap:
            # 获取滚轮滚动的距离
            delta = event.angleDelta().y()
            factor = 1.2 if delta > 0 else 1/1.2
            
            # 计算缩放后的尺寸
            new_scale = self.scale_factor * factor
            # 限制缩放范围
            new_scale = max(0.1, min(new_scale, 10.0))
            
            # 计算缩放中心点（鼠标位置）
            mouse_x = event.position().x()
            mouse_y = event.position().y()
            
            # 计算缩放前的图像位置
            img_x_before = (mouse_x - self.offset_x) / self.scale_factor
            img_y_before = (mouse_y - self.offset_y) / self.scale_factor
            
            # 更新缩放因子
            self.scale_factor = new_scale
            
            # 计算新的偏移量，保持缩放中心不变
            self.offset_x = mouse_x - img_x_before * self.scale_factor
            self.offset_y = mouse_y - img_y_before * self.scale_factor
            
            self.update()

    def clear_points(self):
        """清空所有点"""
        self.analyzer.clear_points()
        self.selected_point_id = None
        self.update()

    def remove_selected_point(self):
        """移除选中的点"""
        if self.selected_point_id is not None:
            self.analyzer.remove_point(self.selected_point_id)
            self.selected_point_id = None
            self.update()


class ImageComparisonApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("图像LAB值分析与调色建议工具")
        self.setGeometry(100, 100, 1400, 800)

        # 创建中央窗口部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # 左侧：参考图像区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        left_title = QLabel("参考图像（大师作品）")
        left_title.setAlignment(Qt.AlignCenter)
        left_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        left_layout.addWidget(left_title)
        
        self.left_viewer = ImageViewer()
        left_layout.addWidget(self.left_viewer)
        
        # 左侧控制按钮
        left_controls = QHBoxLayout()
        self.left_load_btn = QPushButton("加载参考图")
        self.left_load_btn.clicked.connect(self.load_left_image)
        left_controls.addWidget(self.left_load_btn)
        
        self.left_clear_btn = QPushButton("清空点")
        self.left_clear_btn.clicked.connect(self.left_viewer.clear_points)
        left_controls.addWidget(self.left_clear_btn)
        
        left_layout.addLayout(left_controls)
        
        # 右侧：待调整图像区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        right_title = QLabel("待调整图像")
        right_title.setAlignment(Qt.AlignCenter)
        right_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        right_layout.addWidget(right_title)
        
        self.right_viewer = ImageViewer()
        right_layout.addWidget(self.right_viewer)
        
        # 右侧控制按钮
        right_controls = QHBoxLayout()
        self.right_load_btn = QPushButton("加载待调整图")
        self.right_load_btn.clicked.connect(self.load_right_image)
        right_controls.addWidget(self.right_load_btn)
        
        self.right_clear_btn = QPushButton("清空点")
        self.right_clear_btn.clicked.connect(self.right_viewer.clear_points)
        right_controls.addWidget(self.right_clear_btn)
        
        right_layout.addLayout(right_controls)
        
        # 添加左右面板到分割器
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([700, 700])  # 初始平分
        
        # 右侧：控制面板和结果区域
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        
        # 点信息显示区域
        points_group = QGroupBox("点信息")
        points_layout = QVBoxLayout(points_group)
        
        self.points_info = QTextEdit()
        self.points_info.setMaximumHeight(200)
        self.points_info.setReadOnly(True)
        points_layout.addWidget(self.points_info)
        
        # 调色建议显示区域
        suggestion_group = QGroupBox("调色建议")
        suggestion_layout = QVBoxLayout(suggestion_group)
        
        self.suggestion_text = QTextEdit()
        self.suggestion_text.setReadOnly(True)
        suggestion_layout.addWidget(self.suggestion_text)
        
        # 计算建议按钮
        self.calculate_btn = QPushButton("计算调色建议")
        self.calculate_btn.clicked.connect(self.calculate_adjustments)
        suggestion_layout.addWidget(self.calculate_btn)
        
        # 添加到控制布局
        control_layout.addWidget(points_group)
        control_layout.addWidget(suggestion_group)
        control_layout.addStretch()
        
        splitter.addWidget(control_widget)
        splitter.setSizes([700, 700, 400])  # 左右图像各占700，控制面板占400
        
        # 初始化点列表
        self.current_point_info = None

    def load_left_image(self):
        """加载左侧参考图像"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择参考图像", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if file_path:
            try:
                self.left_viewer.load_image(file_path)
                self.update_points_info()
            except Exception as e:
                print(f"加载图片失败: {e}")

    def load_right_image(self):
        """加载右侧待调整图像"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择待调整图像", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if file_path:
            try:
                self.right_viewer.load_image(file_path)
                self.update_points_info()
            except Exception as e:
                print(f"加载图片失败: {e}")

    def on_point_added(self, point):
        """当添加点时调用"""
        self.update_points_info()

    def on_point_selected(self, point):
        """当选中点时调用"""
        self.update_points_info()

    def update_points_info(self):
        """更新点信息显示"""
        left_points = self.left_viewer.analyzer.get_all_points()
        right_points = self.right_viewer.analyzer.get_all_points()
        
        info_text = "左侧参考图点信息:\n"
        for point in left_points:
            info_text += f"  点 {point.id}: 位置({point.x}, {point.y}), LAB值({point.lab_value[0]:.2f}, {point.lab_value[1]:.2f}, {point.lab_value[2]:.2f})\n"
        
        info_text += "\n右侧待调整图点信息:\n"
        for point in right_points:
            info_text += f"  点 {point.id}: 位置({point.x}, {point.y}), LAB值({point.lab_value[0]:.2f}, {point.lab_value[1]:.2f}, {point.lab_value[2]:.2f})\n"
        
        self.points_info.setPlainText(info_text)

    def calculate_adjustments(self):
        """计算调色建议"""
        left_points = self.left_viewer.analyzer.get_all_points()
        right_points = self.right_viewer.analyzer.get_all_points()
        
        if not left_points or not right_points:
            self.suggestion_text.setPlainText("请在左右两图中都添加至少一个点进行对比")
            return
        
        # 确保点的数量匹配（用户需要手动匹配点）
        min_points = min(len(left_points), len(right_points))
        if min_points == 0:
            self.suggestion_text.setPlainText("请在左右两图中都添加点进行对比")
            return
        
        suggestions_text = "调色建议:\n\n"
        
        for i in range(min_points):
            left_point = left_points[i]
            right_point = right_points[i]
            
            # 计算调整建议
            suggestions = get_adjustment_suggestions(right_point.lab_value, left_point.lab_value)
            
            suggestions_text += f"点 {left_point.id} (参考) -> 点 {right_point.id} (待调整):\n"
            suggestions_text += f"  建议曝光调整: {suggestions['exposure']:.2f}\n"
            suggestions_text += f"  建议色温调整: {suggestions['temperature']:.2f}\n"
            suggestions_text += f"  建议色调调整: {suggestions['tint']:.2f}\n"
            suggestions_text += f"  建议色相调整: {suggestions['hue']:.2f}\n"
            suggestions_text += f"  建议饱和度调整: {suggestions['saturation']:.2f}\n"
            suggestions_text += f"  建议亮度调整: {suggestions['lightness']:.2f}\n\n"
        
        self.suggestion_text.setPlainText(suggestions_text)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageComparisonApp()
    window.show()
    sys.exit(app.exec())