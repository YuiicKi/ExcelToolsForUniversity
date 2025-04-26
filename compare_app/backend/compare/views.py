from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import ExcelFile, ComparisonResult
from .serializers import ExcelFileSerializer, ComparisonResultSerializer
import pandas as pd
import os
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import HttpResponse
import io
from openpyxl import load_workbook
import re
import difflib
import numpy as np

# Create your views here.
class ExcelFileViewSet(viewsets.ModelViewSet):
    queryset = ExcelFile.objects.all()
    serializer_class = ExcelFileSerializer

class ComparisonResultViewSet(viewsets.ModelViewSet):
    queryset = ComparisonResult.objects.all()
    serializer_class = ComparisonResultSerializer
    parser_classes = [MultiPartParser, FormParser]
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def compare_files(self, request):
        try:
            file1_file = request.FILES.get('file1')
            file2_file = request.FILES.get('file2')
            column1 = request.data.get('column1')
            column2 = request.data.get('column2')
            
            if not all([file1_file, file2_file, column1, column2]):
                return Response({'error': '缺少必要参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件并获取路径
            excel1 = ExcelFile.objects.create(file=file1_file, name=file1_file.name)
            excel2 = ExcelFile.objects.create(file=file2_file, name=file2_file.name)
            
            file1_path = excel1.file.path
            file2_path = excel2.file.path
            
            df1 = pd.read_excel(file1_path, usecols=column1)
            df2 = pd.read_excel(file2_path, usecols=column2)
            
            col1_data = df1.iloc[:, 0].dropna().astype(str).str.strip().tolist()
            col2_data = df2.iloc[:, 0].dropna().astype(str).str.strip().tolist()
            
            missing = [name for name in col1_data if name not in col2_data]
            
            comparison = ComparisonResult.objects.create(
                file1=excel1,
                file2=excel2,
                column1=column1,
                column2=column2,
                result={'missing': missing}
            )
            
            serializer = self.get_serializer(comparison)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# 地址比对工具函数
def address_similarity(addr1, addr2):
    """
    比较两个地址的相似度
    """
    if not isinstance(addr1, str) or not isinstance(addr2, str):
        return 0.0
    
    # 清理地址字符串
    addr1 = re.sub(r'[\s,，。、\(\)（）\[\]【】]', '', addr1)
    addr2 = re.sub(r'[\s,，。、\(\)（）\[\]【】]', '', addr2)
    
    # 如果任一地址为空，返回0
    if not addr1 or not addr2:
        return 0.0
    
    # 使用difflib计算相似度
    similarity = difflib.SequenceMatcher(None, addr1, addr2).ratio()
    
    # 检查一个地址是否包含在另一个地址中
    if addr1 in addr2 or addr2 in addr1:
        similarity = max(similarity, 0.8)  # 如果有包含关系，相似度至少为0.8
    
    # 提取省市信息进行比较
    province_city1 = extract_province_city(addr1)
    province_city2 = extract_province_city(addr2)
    
    if province_city1 and province_city2 and province_city1 == province_city2:
        similarity = max(similarity, 0.7)  # 如果省市相同，相似度至少为0.7
    
    # 打印地址比对信息
    print(f"地址比对: '{addr1}' vs '{addr2}', 相似度: {similarity:.4f}")
    
    return similarity

def extract_province_city(address):
    """
    从地址中提取省市信息
    """
    if not isinstance(address, str) or not address:
        return ""
    
    # 省级匹配
    provinces = ["北京", "天津", "上海", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江", 
                "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南", 
                "广东", "海南", "四川", "贵州", "云南", "陕西", "甘肃", "青海", "台湾", 
                "内蒙古", "广西", "西藏", "宁夏", "新疆", "香港", "澳门"]
    
    # 直辖市需要特殊处理
    direct_cities = ["北京", "天津", "上海", "重庆"]
    
    province = ""
    city = ""
    
    # 查找省份
    for p in provinces:
        if p in address:
            province = p
            break
    
    # 如果是直辖市，省市相同
    if province in direct_cities:
        return province + province
    
    # 查找城市
    if province:
        # 在省份后面查找市
        city_match = re.search(f"{province}[^市]*市", address)
        if city_match:
            city_full = city_match.group(0)
            city = re.search(r"[^省]+市", city_full)
            if city:
                city = city.group(0)
    
    # 如果没有找到省份，尝试直接查找市
    if not province:
        city_match = re.search(r"[\u4e00-\u9fa5]+市", address)
        if city_match:
            city = city_match.group(0)
    
    return province + city

class TemplateFillViewSet(viewsets.ViewSet):
    parser_classes = [MultiPartParser, FormParser]
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def fill_template(self, request):
        try:
            stats_file = request.FILES.get('stats_file')
            template_file = request.FILES.get('template_file')
            output_filename = request.data.get('output_filename', '离返校去向表.xlsx')
            use_info_file = request.data.get('use_info_file', 'false').lower() == 'true'
            info_file = request.FILES.get('info_file') if use_info_file else None
            
            if not all([stats_file, template_file]):
                return Response({'error': '缺少必要参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            if use_info_file and not info_file:
                return Response({'error': '缺少信息文件'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 读取统计表数据
            stats_df = pd.read_excel(stats_file)
            
            # 如果使用信息文件，读取信息文件
            info_df = None
            if use_info_file:
                # 先读取前两行查看表头
                header_df = pd.read_excel(info_file, nrows=2, header=None)
                print(f"信息表前两行: \n{header_df}")
                
                # 正确读取信息表，使用第二行（索引1）作为列名
                info_df = pd.read_excel(info_file, header=1)
                print(f"使用第二行作为列名读取数据，列名: {list(info_df.columns)}")
                
                # 确保学号列是字符串类型
                if '学号' in info_df.columns:
                    info_df['学号'] = info_df['学号'].astype(str)
                
                # 输出第一行数据示例
                if not info_df.empty:
                    print(f"信息表第一行数据: {info_df.iloc[0].to_dict()}")
            
            # 统计表列名映射到模板表列名
            column_mapping = {
                '请输入你的姓名（必填）': '姓名',
                '请输入你的学号（必填）': '学号',
                '是否离校（必填）': '是否离校',
                '请输入离校时间（必填）': '离校时间',
                '请输入离校去向（必填）': '离校去向（详细填写）',
                '请输入返校时间（必填）': '返校时间',
                # '签字确认（必填）': '学生签字'  # 注释掉学生签字的逻辑
            }
            
            # 标准化日期格式的函数
            def standardize_date(date_str):
                if not date_str or not isinstance(date_str, str):
                    return date_str
                
                # 去除所有空白字符
                date_str = re.sub(r'\s+', '', date_str)
                
                # 处理年份前缀
                date_str = re.sub(r'^\d{4}\.', '', date_str)
                date_str = re.sub(r'^\d{4}年', '', date_str)
                
                # 匹配各种格式的日期
                match = re.search(r'(\d{1,2})[\.月](\d{1,2})(?:日|号)?', date_str)
                if match:
                    month, day = match.groups()
                    return f"{month}.{day}"
                
                # 如果只有一个数字，假设是日期
                match = re.search(r'^(\d{1,2})$', date_str)
                if match:
                    day = match.group(1)
                    # 假设是5月份（根据实际情况调整）
                    return f"5.{day}"
                
                # 如果是0，返回空字符串
                if date_str == '0':
                    return ''
                
                return date_str
            
            # 加载模板文件
            template_wb = load_workbook(template_file)
            template_ws = template_wb.active
            
            # 提取班级和假期信息从文件名
            class_name = ''
            holiday_name = ''
            try:
                file_name = stats_file.name
                match = re.search(r'(\d+级[^班]+班)([^离]+假期)', file_name)
                if match:
                    class_name = match.group(1)
                    holiday_name = match.group(2)
            except Exception as e:
                print(f"提取文件名信息失败: {e}")
            
            # 更新标题行
            if class_name and holiday_name:
                title_cell = template_ws['A1']
                if title_cell.value and isinstance(title_cell.value, str):
                    title_cell.value = f"{class_name}{holiday_name}离校去向统计表"
            
            # 从第3行开始填充数据（假设前两行是标题和表头）
            start_row = 3
            
            # 处理数据：标准化日期格式和处理不离校的情况
            for col in ['请输入离校时间（必填）', '请输入返校时间（必填）']:
                if col in stats_df.columns:
                    stats_df[col] = stats_df[col].apply(lambda x: standardize_date(str(x)) if pd.notna(x) else '')
            
            # 处理不离校的情况
            if '是否离校（必填）' in stats_df.columns:
                for idx, row in stats_df.iterrows():
                    if pd.notna(row['是否离校（必填）']) and str(row['是否离校（必填）']).strip().lower() in ['否', 'no', '不', '不离校']:
                        stats_df.at[idx, '请输入离校时间（必填）'] = '不离校'
                        stats_df.at[idx, '请输入离校去向（必填）'] = '不离校'
                        stats_df.at[idx, '请输入返校时间（必填）'] = '不离校'
            
            # 如果使用信息文件，处理离校去向
            unmatched_students = []
            print("开始处理学生离校去向填充...")

            # 查找信息表中的家庭地址字段
            home_address_column = None
            if use_info_file and info_df is not None:
                print(f"信息表列名: {list(info_df.columns)}")
                for column in info_df.columns:
                    if "家庭地址" in column or "家庭住址" in column:
                        home_address_column = column
                        print(f"找到家庭地址列: {column}")
                        break
                
                if not home_address_column:
                    print("提示: 在信息文件中找不到家庭地址列!")
                    print(f"尝试使用其他列作为家庭地址...")
                    # 尝试使用其他列作为家庭地址
                    possible_columns = [column for column in info_df.columns if column.strip()]
                    print(f"可能的列: {possible_columns}")
                    # 如果有列，使用最后一个列作为家庭地址
                    if possible_columns:
                        home_address_column = possible_columns[-1]  # 使用最后一个列作为家庭地址
                        print(f"使用列 {home_address_column} 作为家庭地址")
                
                if home_address_column:
                    print(f"开始处理学生信息...")
                    print(f"统计表行数: {len(stats_df)}")
                    print(f"信息文件行数: {len(info_df)}")
                    
                    # 打印信息文件第一行数据
                    if not info_df.empty:
                        print(f"信息文件第一行数据: {info_df.iloc[0].to_dict()}")
                    
                    for idx, row in stats_df.iterrows():
                        # 处理离校的学生
                        if '是否离校（必填）' in stats_df.columns and pd.notna(row['是否离校（必填）']) \
                           and str(row['是否离校（必填）']).strip().lower() not in ['否', 'no', '不', '不离校']:
                            
                            # 获取学生姓名和学号
                            student_name = row.get('请输入你的姓名（必填）', '')
                            student_id = row.get('请输入你的学号（必填）', '')
                            destination = row.get('请输入离校去向（必填）', '')
                            
                            print(f"处理学生: {student_name}, 学号: {student_id}, 离校去向: {destination}")
                            
                            # 在信息文件中查找学生
                            student_info = None
                            if student_id and '学号' in info_df.columns:
                                student_info = info_df[info_df['学号'] == str(student_id)]
                            
                            if student_info is None or student_info.empty:
                                if student_name and '姓名' in info_df.columns:
                                    student_info = info_df[info_df['姓名'] == student_name]
                            
                            # 如果找到学生
                            if student_info is not None and not student_info.empty:
                                home_address = student_info.iloc[0].get(home_address_column, '')
                                
                                # 输出学生信息和相似度
                                print(f"学号: {student_id}...姓名: {student_name}...离校去向: {destination}...家庭地址: {home_address}")
                                
                                # 如果离校去向是"家"或"回家"，使用家庭住址
                                if isinstance(destination, str) and destination.strip() in ['家', '回家']:
                                    print(f"学生 {student_name}({student_id}) 离校去向为'家'，直接使用家庭地址")
                                    stats_df.at[idx, '请输入离校去向（必填）'] = home_address
                                # 如果离校去向不是"家"或"回家"，检查是否有相同的省市
                                elif isinstance(destination, str) and len(destination.strip()) > 0:
                                    # 计算相似度
                                    similarity = address_similarity(destination, home_address)
                                    print(f"学号: {student_id}...姓名: {student_name}...相似度: {similarity:.4f}")
                                    
                                    # 降低相似度阈值到0.5
                                    if similarity >= 0.2:  # 相似度阈值
                                        print(f"学生 {student_name}({student_id}) 离校去向与家庭地址相似度高，使用家庭地址")
                                        stats_df.at[idx, '请输入离校去向（必填）'] = home_address
                                    else:
                                        print(f"学生 {student_name}({student_id}) 离校去向与家庭地址相似度低，保持原值")
                                        # 记录未匹配的学生
                                        unmatched_students.append({
                                            '姓名': student_name,
                                            '学号': student_id,
                                            '离校去向': destination,
                                            '家庭地址': home_address,
                                            '相似度': similarity
                                        })
                            else:
                                # 记录未匹配的学生
                                if student_name or student_id:
                                    unmatched_students.append({
                                        '姓名': student_name,
                                        '学号': student_id,
                                        '离校去向': destination,
                                        '家庭地址': '未找到',
                                        '相似度': 0
                                    })
            
            # 按学号排序（如果有学号列）
            if '请输入你的学号（必填）' in stats_df.columns:
                # 确保学号是字符串类型
                stats_df['请输入你的学号（必填）'] = stats_df['请输入你的学号（必填）'].astype(str)
                # 按学号排序
                stats_df = stats_df.sort_values(by='请输入你的学号（必填）')
            
            # 遍历统计表数据并填充到模板中
            for index, row in stats_df.iterrows():
                # 当前行号（考虑到索引重置）
                current_row = start_row + stats_df.index.get_indexer([index])[0]
                
                # 序号
                template_ws.cell(row=current_row, column=1, value=stats_df.index.get_indexer([index])[0] + 1)
                
                # 填充其他列
                col_index = 2  # 从第2列开始（姓名）
                for stats_col, template_col in column_mapping.items():
                    if stats_col in stats_df.columns:
                        value = row.get(stats_col, '')
                        template_ws.cell(row=current_row, column=col_index, value=value)
                    col_index += 1
            
            # 删除多余的行（从最后一个数据行之后开始）
            last_row = start_row + len(stats_df) - 1
            max_row = template_ws.max_row
            
            if max_row > last_row:
                # 删除多余的行
                for row_idx in range(max_row, last_row, -1):
                    template_ws.delete_rows(row_idx)
            
            # 保存到内存中
            output = io.BytesIO()
            template_wb.save(output)
            output.seek(0)
            
            # 如果有未匹配的学生，添加到响应中
            if unmatched_students and len(unmatched_students) > 0:
                print(f"未匹配的学生列表: {unmatched_students}")
                
                # 将未匹配学生列表转换为JSON字符串
                import json
                import base64
                
                # 将Excel文件转换为Base64编码的字符串
                excel_base64 = base64.b64encode(output.getvalue()).decode('utf-8')
                
                # 创建一个包含Excel文件和未匹配学生列表的响应
                response_data = {
                    'unmatched_students': unmatched_students,
                    'unmatched_count': len(unmatched_students),
                    'excel_file': excel_base64,
                    'filename': output_filename
                }
                
                # 返回JSON响应
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # 将Excel文件转换为Base64编码的字符串
                import base64
                excel_base64 = base64.b64encode(output.getvalue()).decode('utf-8')
                
                # 创建一个只包含Excel文件的响应
                response_data = {
                    'unmatched_students': [],
                    'unmatched_count': 0,
                    'excel_file': excel_base64,
                    'filename': output_filename
                }
                
                # 返回JSON响应
                return Response(response_data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
