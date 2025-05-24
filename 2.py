import re
import os

# 文件路径 (请确保这个路径是正确的)
file_path = '/Users/yuii/data_strings.txt'

# 更宽松的正则表达式: W[ 后跟任意字符 (非贪婪) 直到 ]
pattern = r"W\[.*?\]"

found_matches = []

try:
    # 检查文件是否存在
    if not os.path.exists(file_path):
        print(f"错误：文件未找到于 '{file_path}'")
    else:
        # 使用 'utf-8' 编码打开文件，并忽略可能存在的解码错误
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            # 读取整个文件内容
            content = f.read()
            # 在整个内容中查找所有匹配项
            found_matches = re.findall(pattern, content)

        # 打印所有找到的匹配项
        if found_matches:
            print(f"在文件 '{file_path}' 中找到的所有 W[...] 匹配项:")
            # 为了更好的可读性，可以每行打印一个
            for match in found_matches:
                print(match)
            # 如果匹配项太多，只想看一部分，可以这样：
            # print(found_matches[:20]) # 只打印前20个
        else:
            print(f"在文件 '{file_path}' 中仍未找到任何 W[...] 匹配项。请手动检查文件内容确认模式。")

except Exception as e:
    print(f"读取或处理文件时发生错误: {e}")