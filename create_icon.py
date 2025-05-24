#!/usr/bin/env python
# -*- coding: utf-8 -*-

from PIL import Image, ImageDraw
import os

# 创建一个512x512的图标
def create_icon():
    # 创建一个512x512的空白图像，白色背景
    img = Image.new('RGB', (512, 512), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # 绘制一个蓝色的圆形
    draw.ellipse((100, 100, 412, 412), fill=(65, 105, 225))
    
    # 绘制一个绿色的矩形
    draw.rectangle((150, 150, 362, 362), fill=(46, 139, 87))
    
    # 保存图标
    img.save('icon.png')
    print(f"已创建图标: {os.path.abspath('icon.png')}")

if __name__ == '__main__':
    create_icon()
