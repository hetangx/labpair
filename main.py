"""
图像调色分析工具 - MVP版本
支持双图加载、标记点管理、LAB值显示和调色建议生成
"""
import sys
import json
import os
from typing import Dict, List, Tuple, Optional

import cv2
import numpy as np
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QFileDialog, QScrollArea, QGroupBox,
    QSpinBox, QDoubleSpinBox, QCheckBox, QFormLayout, QSplitter
)
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QImage, QPixmap, QPainter, QPen, QBrush, QColor
from PIL import Image


class ImageViewer(QWidget):
    """图像显示组件，支持标记点"""
    
    def __init__(self):
        super().__init__()
        self.image = None
        self.image_path = None
        self.scale_factor = 1.0
        self.offset = QPoint(0, 0)
        self.drag_start_pos = None
        self.is_dragging = False
        self.points = {}  # {point_id: {'pos': QPoint, 'lab': tuple, 'name': str}}
        self.selected_point = None
        self.on_point_moved = None  # 回调函数
        
    def load_image(self, image_path: str):
        """加载图像"""
        self.image_path = image_path
        pil_image = Image.open(image_path)
        # 转换为RGB（如果需要）
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        # 转换为OpenCV格式
        cv_image = np.array(pil_image)
        cv_image = cv2.cvtColor(cv_image, cv2.COLOR_RGB2BGR)
        self.image = cv_image
        self.scale_factor = 1.0
        self.offset = QPoint(0, 0)
        self.points = {}
        self.selected_point = None
        self.update()
        
    def paintEvent(self, event):
        """绘制图像和标记点"""
        if self.image is None:
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 计算绘制位置
        h, w = self.image.shape[:2]
        scaled_w = int(w * self.scale_factor)
        scaled_h = int(h * self.scale_factor)
        
        # 绘制图像
        qimage = self.cv_to_qt_image(self.image)
        scaled_qimage = qimage.scaled(scaled_w, scaled_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        draw_x = self.offset.x()
        draw_y = self.offset.y()
        painter.drawImage(draw_x, draw_y, scaled_qimage)
        
        # 绘制标记点
        for point_id, point_data in self.points.items():
            pos = point_data['pos']
            screen_pos = self.image_to_screen(pos)
            
            # 绘制点
            if point_id == self.selected_point:
                painter.setPen(QPen(QColor(255, 0, 0), 3))
                painter.setBrush(QBrush(QColor(255, 0, 0, 100)))
            else:
                painter.setPen(QPen(QColor(0, 255, 0), 2))
                painter.setBrush(QBrush(QColor(0, 255, 0, 100)))
                
            painter.drawEllipse(screen_pos, 8, 8)
            
            # 绘制编号
            painter.setPen(QPen(QColor(0, 0, 0)))
            painter.drawText(screen_pos.x() + 10, screen_pos.y() - 10, str(point_id))
    
    def cv_to_qt_image(self, cv_image):
        """将OpenCV图像转换为Qt图像"""
        h, w, ch = cv_image.shape
        bytes_per_line = ch * w
        q_image = QImage(cv_image.data, w, h, bytes_per_line, QImage.Format_BGR888)
        return q_image
    
    def image_to_screen(self, pos: QPoint) -> QPoint:
        """将图像坐标转换为屏幕坐标"""
        x = int(pos.x() * self.scale_factor) + self.offset.x()
        y = int(pos.y() * self.scale_factor) + self.offset.y()
        return QPoint(x, y)
    
    def screen_to_image(self, pos: QPoint) -> QPoint:
        """将屏幕坐标转换为图像坐标"""
        x = int((pos.x() - self.offset.x()) / self.scale_factor)
        y = int((pos.y() - self.offset.y()) / self.scale_factor)
        return QPoint(x, y)
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            image_pos = self.screen_to_image(event.pos())
            # 检查是否点击了现有标记点
            clicked_point = None
            for point_id, point_data in self.points.items():
                point_screen_pos = self.image_to_screen(point_data['pos'])
                distance = ((event.pos().x() - point_screen_pos.x())**2 + 
                           (event.pos().y() - point_screen_pos.y())**2)**0.5
                if distance <= 10:  # 点击半径
                    clicked_point = point_id
                    break
            
            if clicked_point is not None:
                # 选中现有标记点
                self.selected_point = clicked_point
                self.drag_start_pos = event.pos()
                self.is_dragging = True
            else:
                # 添加新标记点
                if self.image is not None:
                    h, w = self.image.shape[:2]
                    if 0 <= image_pos.x() < w and 0 <= image_pos.y() < h:
                        # 计算LAB值
                        bgr_pixel = self.image[image_pos.y(), image_pos.x()]
                        lab_value = self.bgr_to_lab(bgr_pixel)
                        
                        # 添加新点
                        new_id = len(self.points) + 1
                        self.points[new_id] = {
                            'pos': image_pos,
                            'lab': lab_value,
                            'name': f'点{new_id}'
                        }
                        self.selected_point = new_id
                        self.update()
                        
                        # 通知父组件点已移动
                        if self.on_point_moved:
                            self.on_point_moved()
        
        elif event.button() == Qt.RightButton:
            # 右键删除选中的点
            if self.selected_point is not None:
                del self.points[self.selected_point]
                self.selected_point = None
                self.update()
                
                # 通知父组件点已移动
                if self.on_point_moved:
                    self.on_point_moved()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.is_dragging and self.selected_point is not None:
            # 拖拽标记点
            image_pos = self.screen_to_image(event.pos())
            if self.image is not None:
                h, w = self.image.shape[:2]
                if 0 <= image_pos.x() < w and 0 <= image_pos.y() < h:
                    self.points[self.selected_point]['pos'] = image_pos
                    # 更新LAB值
                    bgr_pixel = self.image[image_pos.y(), image_pos.x()]
                    lab_value = self.bgr_to_lab(bgr_pixel)
                    self.points[self.selected_point]['lab'] = lab_value
                    self.update()
                    
                    # 通知父组件点已移动
                    if self.on_point_moved:
                        self.on_point_moved()
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        self.is_dragging = False
        self.drag_start_pos = None
    
    def wheelEvent(self, event):
        """鼠标滚轮缩放"""
        if event.angleDelta().y() > 0:
            self.scale_factor *= 1.1
        else:
            self.scale_factor *= 0.9
        self.update()
    
    def bgr_to_lab(self, bgr_pixel):
        """将BGR像素值转换为LAB值"""
        # 转换为float32并归一化
        bgr_normalized = np.array([[[bgr_pixel[2]/255.0, bgr_pixel[1]/255.0, bgr_pixel[0]/255.0]]], dtype=np.float32)
        # BGR转LAB
        lab = cv2.cvtColor(bgr_normalized, cv2.COLOR_BGR2LAB)[0, 0]
        return (float(lab[0]), float(lab[1]), float(lab[2]))
    
    def rename_point(self, point_id: int, new_name: str):
        """重命名标记点"""
        if point_id in self.points:
            self.points[point_id]['name'] = new_name
            self.update()


class ColorAnalysisTool(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("图像调色分析工具 - MVP")
        self.setGeometry(100, 100, 1400, 800)
        
        # 创建主部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # 左侧：参考图
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        left_title = QLabel("参考图（大师作品）")
        left_title.setAlignment(Qt.AlignCenter)
        left_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        left_layout.addWidget(left_title)
        
        self.ref_viewer = ImageViewer()
        left_layout.addWidget(self.ref_viewer)
        
        # 参考图控制按钮
        ref_controls = QHBoxLayout()
        self.ref_load_btn = QPushButton("加载参考图")
        self.ref_load_btn.clicked.connect(self.load_ref_image)
        ref_controls.addWidget(self.ref_load_btn)
        
        left_layout.addLayout(ref_controls)
        
        # 右侧：用户图
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        right_title = QLabel("用户图（待调色作品）")
        right_title.setAlignment(Qt.AlignCenter)
        right_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        right_layout.addWidget(right_title)
        
        self.user_viewer = ImageViewer()
        right_layout.addWidget(self.user_viewer)
        
        # 用户图控制按钮
        user_controls = QHBoxLayout()
        self.user_load_btn = QPushButton("加载用户图")
        self.user_load_btn.clicked.connect(self.load_user_image)
        user_controls.addWidget(self.user_load_btn)
        
        right_layout.addLayout(user_controls)
        
        # 添加到分割器
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([700, 700])  # 初始平分
        
        # 右侧面板：标记点管理
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # 连接标记点移动事件
        self.ref_viewer.on_point_moved = self.on_points_changed
        self.user_viewer.on_point_moved = self.on_points_changed
        
        # 初始化
        self.correspondences = {}  # {user_point_id: ref_point_id}
        self.analysis_results = ""
        
    def create_right_panel(self) -> QWidget:
        """创建右侧控制面板"""
        panel = QWidget()
        panel.setMaximumWidth(400)
        panel_layout = QVBoxLayout(panel)
        
        # 标记点管理组
        points_group = QGroupBox("标记点管理")
        points_layout = QVBoxLayout(points_group)
        
        # 对应关系设置
        correspondence_group = QGroupBox("对应关系设置")
        correspondence_layout = QFormLayout(correspondence_group)
        
        self.correspondence_controls = {}
        
        # 生成调色建议按钮
        self.analyze_btn = QPushButton("生成调色建议")
        self.analyze_btn.clicked.connect(self.analyze_colors)
        correspondence_layout.addWidget(self.analyze_btn)
        
        points_layout.addWidget(correspondence_group)
        
        # 分析结果组
        analysis_group = QGroupBox("调色建议")
        analysis_layout = QVBoxLayout(analysis_group)
        
        self.analysis_result_label = QLabel("请先添加标记点并设置对应关系")
        self.analysis_result_label.setWordWrap(True)
        analysis_layout.addWidget(self.analysis_result_label)
        
        # 保存按钮
        save_btn = QPushButton("保存配置")
        save_btn.clicked.connect(self.save_config)
        analysis_layout.addWidget(save_btn)
        
        points_layout.addWidget(analysis_group)
        
        panel_layout.addWidget(points_group)
        panel_layout.addStretch()
        
        return panel
    
    def load_ref_image(self):
        """加载参考图"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择参考图", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if file_path:
            self.ref_viewer.load_image(file_path)
            self.update_correspondence_controls()
    
    def load_user_image(self):
        """加载用户图"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择用户图", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        if file_path:
            self.user_viewer.load_image(file_path)
            self.update_correspondence_controls()
    
    def update_correspondence_controls(self):
        """更新对应关系控件"""
        # 这里会在用户添加/删除标记点时更新对应关系选择器
        pass
    
    def on_points_changed(self):
        """当标记点改变时调用"""
        self.update_correspondence_controls()
    
    def analyze_colors(self):
        """分析颜色并生成调色建议"""
        # 获取所有标记点
        ref_points = self.ref_viewer.points
        user_points = self.user_viewer.points
        
        if not ref_points or not user_points:
            self.analysis_result_label.setText("请先在两张图上都添加标记点")
            return
        
        # 简单的LAB差值分析
        analysis_text = "调色建议：\n"
        
        for user_id, user_data in user_points.items():
            if user_id in self.correspondences:
                ref_id = self.correspondences[user_id]
                if ref_id in ref_points:
                    ref_lab = ref_points[ref_id]['lab']
                    user_lab = user_data['lab']
                    
                    # 计算LAB差值
                    l_diff = ref_lab[0] - user_lab[0]  # L通道差值
                    a_diff = ref_lab[1] - user_lab[1]  # a通道差值
                    b_diff = ref_lab[2] - user_lab[2]  # b通道差值
                    
                    # 生成建议
                    analysis_text += f"\n{user_data['name']} -> {ref_points[ref_id]['name']}:\n"
                    analysis_text += f"  L: {user_lab[0]:.2f} -> {ref_lab[0]:.2f} (差值: {l_diff:+.2f})\n"
                    analysis_text += f"  a: {user_lab[1]:.2f} -> {ref_lab[1]:.2f} (差值: {a_diff:+.2f})\n"
                    analysis_text += f"  b: {user_lab[2]:.2f} -> {ref_lab[2]:.2f} (差值: {b_diff:+.2f})\n"
                    
                    # 转换为调色参数建议
                    exposure_adj = l_diff / 10.0  # 简单映射
                    temp_adj = a_diff * 10  # 简单映射
                    tint_adj = b_diff * 5   # 简单映射
                    
                    analysis_text += f"  建议调整:\n"
                    analysis_text += f"    曝光: {exposure_adj:+.2f}\n"
                    analysis_text += f"    色温: {temp_adj:+.0f}K\n"
                    analysis_text += f"    色调: {tint_adj:+.1f}\n"
        
        self.analysis_result_label.setText(analysis_text)
    
    def save_config(self):
        """保存当前配置"""
        config = {
            'ref_image': self.ref_viewer.image_path,
            'user_image': self.user_viewer.image_path,
            'ref_points': {
                pid: {
                    'pos': (p['pos'].x(), p['pos'].y()),
                    'lab': p['lab'],
                    'name': p['name']
                } for pid, p in self.ref_viewer.points.items()
            },
            'user_points': {
                pid: {
                    'pos': (p['pos'].x(), p['pos'].y()),
                    'lab': p['lab'],
                    'name': p['name']
                } for pid, p in self.user_viewer.points.items()
            },
            'correspondences': self.correspondences
        }
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存配置", "color_analysis_config.json", "JSON文件 (*.json)"
        )
        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            print(f"配置已保存到: {file_path}")


def main():
    app = QApplication(sys.argv)
    
    # 设置应用程序信息
    app.setApplicationName("图像调色分析工具")
    app.setApplicationVersion("1.0.0")
    
    # 创建主窗口
    window = ColorAnalysisTool()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()