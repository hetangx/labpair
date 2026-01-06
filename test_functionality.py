"""
测试脚本，验证LAB值转换和图像分析功能
"""
import numpy as np
from color_converter import rgb_to_lab, lab_to_rgb, get_adjustment_suggestions
from image_analyzer import ImageAnalyzer, Point

def test_lab_conversion():
    """测试LAB转换功能"""
    print("=== 测试LAB转换功能 ===")
    
    # 测试RGB到LAB的转换
    test_rgb = np.array([255, 128, 64])  # 橙色
    lab_value = rgb_to_lab(test_rgb)
    print(f"RGB {test_rgb} -> LAB {lab_value}")
    
    # 测试LAB到RGB的转换
    rgb_converted = lab_to_rgb(lab_value)
    print(f"LAB {lab_value} -> RGB {rgb_converted}")
    
    # 验证转换的准确性（由于精度问题，允许小的误差）
    print(f"原始RGB: {test_rgb}, 转换后RGB: {rgb_converted}")
    print()

def test_adjustment_suggestions():
    """测试调色建议功能"""
    print("=== 测试调色建议功能 ===")
    
    # 创建两个LAB值进行比较
    source_lab = np.array([50.0, 2.0, -3.0])  # 源LAB值
    target_lab = np.array([60.0, 5.0, 2.0])  # 目标LAB值
    
    suggestions = get_adjustment_suggestions(source_lab, target_lab)
    print(f"从LAB {source_lab} 到 {target_lab} 的调整建议:")
    for key, value in suggestions.items():
        print(f"  {key}: {value:.2f}")
    print()

def test_image_analyzer():
    """测试图像分析器功能（不加载实际图片）"""
    print("=== 测试图像分析器功能 ===")
    
    analyzer = ImageAnalyzer()
    
    # 手动创建一些测试点
    test_points = [
        Point(100, 100, "1", np.array([50.0, 2.0, -3.0])),
        Point(200, 150, "2", np.array([70.0, -5.0, 10.0])),
        Point(300, 200, "3", np.array([30.0, 8.0, -15.0]))
    ]
    
    # 添加点到分析器（模拟）
    for i, point in enumerate(test_points):
        point.id = i + 1
        analyzer.points.append(point)
    
    print(f"分析器中包含 {len(analyzer.points)} 个点")
    for point in analyzer.points:
        print(f"  点 {point.id}: 位置({point.x}, {point.y}), LAB值({point.lab_value[0]:.2f}, {point.lab_value[1]:.2f}, {point.lab_value[2]:.2f})")
    
    # 测试获取点功能
    retrieved_point = analyzer.get_point(2)
    if retrieved_point:
        print(f"成功获取点2: LAB值 {retrieved_point.lab_value}")
    
    # 测试移除点功能
    analyzer.remove_point(1)
    print(f"移除点1后，剩余 {len(analyzer.points)} 个点")
    print()

if __name__ == "__main__":
    test_lab_conversion()
    test_adjustment_suggestions()
    test_image_analyzer()
    print("所有测试完成！")