import numpy as np
from skimage import color
import cv2

def rgb_to_lab(rgb):
    """
    将RGB值转换为LAB值
    :param rgb: RGB值，范围0-255的numpy数组，形状为(3,)或(1,1,3)
    :return: LAB值的numpy数组，形状为(3,)
    """
    # 确保输入是正确的形状
    if len(rgb.shape) == 3:
        rgb = rgb[0, 0]  # 取第一个像素
    
    # 将RGB值归一化到0-1范围
    rgb_normalized = rgb / 255.0
    
    # 转换为LAB
    rgb_normalized = rgb_normalized.reshape(1, 1, 3)
    lab = color.rgb2lab(rgb_normalized)
    
    # 返回LAB值
    return lab[0, 0]

def lab_to_rgb(lab):
    """
    将LAB值转换为RGB值
    :param lab: LAB值的numpy数组，形状为(3,)
    :return: RGB值，范围0-255的numpy数组，形状为(3,)
    """
    # 确保LAB值形状正确
    lab = lab.reshape(1, 1, 3)
    
    # 转换为RGB
    rgb = color.lab2rgb(lab)
    
    # 将RGB值映射回0-255范围
    rgb = np.clip(rgb[0, 0] * 255, 0, 255)
    
    return rgb.astype(np.uint8)

def get_adjustment_suggestions(source_lab, target_lab):
    """
    根据源LAB值和目标LAB值计算调整建议
    :param source_lab: 源LAB值
    :param target_lab: 目标LAB值
    :return: 调整建议字典
    """
    # 计算LAB差异
    lab_diff = target_lab - source_lab
    
    # 基于LAB差异生成调整建议
    suggestions = {
        'exposure': float(lab_diff[0]),  # L通道影响曝光
        'temperature': float(lab_diff[1]),  # a通道影响色温
        'tint': float(lab_diff[2]),  # b通道影响色调
    }
    
    # 基于LAB值计算HSV调整建议（避免HSL，因为OpenCV使用HSV）
    source_rgb = lab_to_rgb(source_lab)
    target_rgb = lab_to_rgb(target_lab)
    
    # 确保RGB值在正确的范围内
    source_rgb = np.clip(source_rgb, 0, 255).astype(np.uint8)
    target_rgb = np.clip(target_rgb, 0, 255).astype(np.uint8)
    
    source_hsv = cv2.cvtColor(np.uint8([[source_rgb]]), cv2.COLOR_RGB2HSV)[0][0]
    target_hsv = cv2.cvtColor(np.uint8([[target_rgb]]), cv2.COLOR_RGB2HSV)[0][0]
    
    # 计算HSV差异
    hue_diff = target_hsv[0] - source_hsv[0]
    # 处理色相的环绕问题（0-179在OpenCV中）
    if hue_diff > 90:
        hue_diff -= 180
    elif hue_diff < -90:
        hue_diff += 180
    
    suggestions['hue'] = float(hue_diff)
    suggestions['saturation'] = float(target_hsv[1] - source_hsv[1])
    suggestions['value'] = float(target_hsv[2] - source_hsv[2])  # 使用V（明度）而不是L（亮度）
    
    return suggestions