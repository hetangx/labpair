"""
创建测试图片的脚本
用于测试图像调色分析工具
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def create_test_image_1():
    """创建第一张测试图片（参考图）"""
    # 创建一个渐变背景
    width, height = 800, 600
    image = Image.new('RGB', (width, height))
    pixels = image.load()
    
    for y in range(height):
        for x in range(width):
            # 创建一个从左到右的渐变效果
            r = int(100 + 100 * x / width)
            g = int(150 + 50 * y / height)
            b = int(200 - 100 * x / width)
            pixels[x, y] = (r, g, b)
    
    # 添加一些几何形状
    draw = ImageDraw.Draw(image)
    
    # 画一个红色圆形
    draw.ellipse([100, 100, 200, 200], fill=(255, 100, 100), outline=(0, 0, 0))
    
    # 画一个蓝色矩形
    draw.rectangle([300, 300, 450, 450], fill=(100, 100, 255), outline=(0, 0, 0))
    
    # 画一个绿色三角形
    draw.polygon([(600, 100), (700, 100), (650, 200)], fill=(100, 255, 100), outline=(0, 0, 0))
    
    # 保存图片
    image.save('/workspace/test_ref_image.jpg')
    print("已创建测试参考图: test_ref_image.jpg")

def create_test_image_2():
    """创建第二张测试图片（用户图）"""
    # 创建一个不同的渐变背景
    width, height = 800, 600
    image = Image.new('RGB', (width, height))
    pixels = image.load()
    
    for y in range(height):
        for x in range(width):
            # 创建一个从上到下的渐变效果
            r = int(150 + 50 * y / height)
            g = int(100 + 100 * x / width)
            b = int(200 - 50 * y / height)
            pixels[x, y] = (r, g, b)
    
    # 添加一些几何形状
    draw = ImageDraw.Draw(image)
    
    # 画一个黄色圆形
    draw.ellipse([150, 150, 250, 250], fill=(255, 255, 100), outline=(0, 0, 0))
    
    # 画一个紫色矩形
    draw.rectangle([350, 350, 500, 500], fill=(200, 100, 255), outline=(0, 0, 0))
    
    # 画一个青色三角形
    draw.polygon([(550, 150), (650, 150), (600, 250)], fill=(100, 255, 255), outline=(0, 0, 0))
    
    # 保存图片
    image.save('/workspace/test_user_image.jpg')
    print("已创建测试用户图: test_user_image.jpg")

if __name__ == "__main__":
    create_test_image_1()
    create_test_image_2()
    print("测试图片创建完成！")