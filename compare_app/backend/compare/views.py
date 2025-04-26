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

class TemplateFillViewSet(viewsets.ViewSet):
    parser_classes = [MultiPartParser, FormParser]
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def fill_template(self, request):
        try:
            stats_file = request.FILES.get('stats_file')
            template_file = request.FILES.get('template_file')
            output_filename = request.data.get('output_filename', '离返校去向表.xlsx')
            
            if not all([stats_file, template_file]):
                return Response({'error': '缺少必要参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 读取统计表数据
            stats_df = pd.read_excel(stats_file)
            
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
            
            # 返回文件
            response = HttpResponse(
                output.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{output_filename}"'
            return response
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
