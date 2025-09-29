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
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import re
import difflib
import numpy as np
import json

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
            
            print(f"比较文件请求参数: file1={file1_file.name if file1_file else None}, file2={file2_file.name if file2_file else None}, column1={column1}, column2={column2}")
            
            if not all([file1_file, file2_file, column1, column2]):
                return Response({'error': '缺少必要参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件并获取路径
            excel1 = ExcelFile.objects.create(file=file1_file, name=file1_file.name)
            excel2 = ExcelFile.objects.create(file=file2_file, name=file2_file.name)
            
            file1_path = excel1.file.path
            file2_path = excel2.file.path
            
            # 读取文件并根据文件类型选择合适的header
            # 班级名单文件（file1）使用第二行作为header
            try:
                df1 = pd.read_excel(file1_path, header=1)
                print(f"班级名单文件列名（第二行）: {list(df1.columns)}")
                if column1 not in df1.columns:
                    # 如果指定列名不存在，尝试使用第一行作为header
                    df1 = pd.read_excel(file1_path, header=0)
                    print(f"班级名单文件列名（第一行）: {list(df1.columns)}")
                    if column1 not in df1.columns:
                        # 如果还是不存在，按列字母处理
                        print(f"使用列字母方式读取班级名单文件: {column1}")
                        df1 = pd.read_excel(file1_path, usecols=column1)
                        col1_data = df1.iloc[:, 0].dropna().astype(str).str.strip().tolist()
                    else:
                        print(f"使用第一行header读取班级名单文件列: {column1}")
                        col1_data = df1[column1].dropna().astype(str).str.strip().tolist()
                else:
                    print(f"使用第二行header读取班级名单文件列: {column1}")
                    col1_data = df1[column1].dropna().astype(str).str.strip().tolist()
            except Exception as e:
                print(f"读取班级名单文件出错: {e}")
                # 如果出错，使用原始方法
                df1 = pd.read_excel(file1_path, usecols=column1)
                col1_data = df1.iloc[:, 0].dropna().astype(str).str.strip().tolist()
            
            # 比较名单文件（file2）使用第一行作为header
            try:
                df2 = pd.read_excel(file2_path, header=0)
                print(f"比较名单文件列名（第一行）: {list(df2.columns)}")
                if column2 not in df2.columns:
                    # 如果指定列名不存在，按列字母处理
                    print(f"使用列字母方式读取比较名单文件: {column2}")
                    df2 = pd.read_excel(file2_path, usecols=column2)
                    col2_data = df2.iloc[:, 0].dropna().astype(str).str.strip().tolist()
                else:
                    print(f"使用第一行header读取比较名单文件列: {column2}")
                    col2_data = df2[column2].dropna().astype(str).str.strip().tolist()
            except Exception as e:
                print(f"读取比较名单文件出错: {e}")
                # 如果出错，使用原始方法
                df2 = pd.read_excel(file2_path, usecols=column2)
                col2_data = df2.iloc[:, 0].dropna().astype(str).str.strip().tolist()
            
            print(f"班级名单数据前5个: {col1_data[:5] if len(col1_data) > 0 else []}")
            print(f"比较名单数据前5个: {col2_data[:5] if len(col2_data) > 0 else []}")
            print(f"班级名单总数: {len(col1_data)}, 比较名单总数: {len(col2_data)}")
            
            missing = [name for name in col1_data if name not in col2_data]
            print(f"缺失名单: {missing[:5] if len(missing) > 5 else missing}")
            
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

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def filter_courses(self, request):
        """
        筛选非公共选修课程
        """
        try:
            file = request.FILES.get('file')
            
            if not file:
                return Response({'error': '缺少文件参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件
            excel_file = ExcelFile.objects.create(file=file, name=file.name)
            file_path = excel_file.file.path
            
            # 读取Excel文件
            # 尝试读取前几行来确定表头位置
            df_header = pd.read_excel(file_path, nrows=5, header=None)
            print(f"表头前5行：\n{df_header}")
            
            # 尝试不同的header位置
            header_row = 0
            for i in range(5):
                try:
                    test_df = pd.read_excel(file_path, header=i)
                    if '课程名称' in test_df.columns and '课程性质' in test_df.columns:
                        header_row = i
                        break
                    elif '课程' in str(test_df.columns).lower() and '性质' in str(test_df.columns).lower():
                        header_row = i
                        break
                except:
                    continue
            
            # 使用确定的header位置读取数据
            df = pd.read_excel(file_path, header=header_row)
            
            print(f"使用header={header_row}，列名：{list(df.columns)}")
            
            # 查找课程名称和课程性质列
            course_name_col = None
            course_type_col = None
            
            for col in df.columns:
                col_str = str(col).strip()
                if '课程名称' in col_str or col_str == '课程名称':
                    course_name_col = col
                elif '课程性质' in col_str or col_str == '课程性质':
                    course_type_col = col
            
            # 如果没找到精确匹配，尝试模糊匹配
            if course_name_col is None:
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    if '课程' in col_str and '名' in col_str:
                        course_name_col = col
                        break
            
            if course_type_col is None:
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    if '性质' in col_str or '类型' in col_str:
                        course_type_col = col
                        break
            
            if course_name_col is None or course_type_col is None:
                return Response({
                    'error': f'未找到必要的列。找到的列名：{list(df.columns)}',
                    'columns': list(df.columns)
                }, status=status.HTTP_400_BAD_REQUEST)
            
            print(f"课程名称列：{course_name_col}")
            print(f"课程性质列：{course_type_col}")
            
            # 筛选非公共选修课程
            filtered_df = df[df[course_type_col].astype(str).str.strip() != '公共选修']
            
            # 获取课程名称列表
            courses = filtered_df[course_name_col].dropna().astype(str).str.strip().tolist()
            
            # 去重
            courses = list(set(courses))
            
            print(f"筛选到的课程：{courses}")
            
            return Response({
                'courses': courses,
                'total_count': len(courses),
                'message': f'成功筛选出{len(courses)}门非公共选修课程'
            })
            
        except Exception as e:
            print(f"筛选课程出错：{str(e)}")
            return Response({'error': f'处理文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def get_file_headers(self, request):
        """
        获取Excel文件的表头信息
        支持指定读取哪一行：file_type参数指定文件类型
        - class: 读取第二行（班级名单）
        - compare: 读取第一行（比较名单）
        """
        try:
            file = request.FILES.get('file')
            file_type = request.data.get('file_type', 'compare')  # 默认为compare类型
            
            if not file:
                return Response({'error': '缺少文件参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件
            excel_file = ExcelFile.objects.create(file=file, name=file.name)
            file_path = excel_file.file.path
            
            # 尝试读取前几行来确定表头
            headers = []
            
            if file_type == 'class':
                # 班级名单文件：优先尝试第二行作为表头（索引为1）
                try:
                    test_df = pd.read_excel(file_path, header=1, nrows=1)
                    test_headers = [str(col).strip() for col in test_df.columns if str(col).strip() and str(col) != 'nan']
                    if len(test_headers) > 0:
                        headers = test_headers
                        print(f"班级名单文件使用第二行作为表头: {headers}")
                except Exception as e:
                    print(f"读取班级名单文件第二行失败: {e}")
                    
                # 如果第二行没有有效数据，再尝试其他行
                if not headers:
                    for i in range(5):
                        try:
                            test_df = pd.read_excel(file_path, header=i, nrows=1)
                            test_headers = [str(col).strip() for col in test_df.columns if str(col).strip() and str(col) != 'nan']
                            if len(test_headers) > 0:
                                headers = test_headers
                                print(f"班级名单文件使用第{i+1}行作为表头: {headers}")
                                break
                        except:
                            continue
            else:
                # 比较名单文件：优先尝试第一行作为表头（索引为0）
                try:
                    test_df = pd.read_excel(file_path, header=0, nrows=1)
                    test_headers = [str(col).strip() for col in test_df.columns if str(col).strip() and str(col) != 'nan']
                    if len(test_headers) > 0:
                        headers = test_headers
                        print(f"比较名单文件使用第一行作为表头: {headers}")
                except Exception as e:
                    print(f"读取比较名单文件第一行失败: {e}")
                    
                # 如果第一行没有有效数据，再尝试其他行
                if not headers:
                    for i in range(5):
                        try:
                            test_df = pd.read_excel(file_path, header=i, nrows=1)
                            test_headers = [str(col).strip() for col in test_df.columns if str(col).strip() and str(col) != 'nan']
                            if len(test_headers) > 0:
                                headers = test_headers
                                print(f"比较名单文件使用第{i+1}行作为表头: {headers}")
                                break
                        except:
                            continue
            
            # 如果还是没有找到，使用默认的列标识
            if not headers:
                headers = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P']
                print(f"使用默认列标识，文件类型: {file_type}")
            
            return Response({
                'headers': headers,
                'file_type': file_type,
                'message': f'成功获取{len(headers)}个表头'
            })
            
        except Exception as e:
            print(f"获取表头出错：{str(e)}")
            return Response({'error': f'处理文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def preview_courses(self, request):
        """
        预览可选课程列表，包含课程名称和学分
        """
        try:
            file = request.FILES.get('file')
            
            if not file:
                return Response({'error': '缺少文件参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件
            excel_file = ExcelFile.objects.create(file=file, name=file.name)
            file_path = excel_file.file.path
            
            # 读取Excel文件
            df_header = pd.read_excel(file_path, nrows=5, header=None)
            print(f"表头前5行：\n{df_header}")
            
            # 尝试不同的header位置
            header_row = 0
            for i in range(5):
                try:
                    test_df = pd.read_excel(file_path, header=i)
                    if '课程名称' in test_df.columns and '课程性质' in test_df.columns:
                        header_row = i
                        break
                    elif '课程' in str(test_df.columns).lower() and '性质' in str(test_df.columns).lower():
                        header_row = i
                        break
                except:
                    continue
            
            # 使用确定的header位置读取数据
            df = pd.read_excel(file_path, header=header_row)
            
            # 查找课程名称、课程性质和学分列
            course_name_col = None
            course_type_col = None
            credit_col = None
            
            for col in df.columns:
                col_str = str(col).strip()
                if '课程名称' in col_str or col_str == '课程名称':
                    course_name_col = col
                elif '课程性质' in col_str or col_str == '课程性质':
                    course_type_col = col
                elif '学分' in col_str or col_str == '学分':
                    credit_col = col
            
            # 如果没找到精确匹配，尝试模糊匹配
            if course_name_col is None:
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    if '课程' in col_str and '名' in col_str:
                        course_name_col = col
                        break
            
            if course_type_col is None:
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    if '性质' in col_str or '类型' in col_str:
                        course_type_col = col
                        break
            
            if credit_col is None:
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    if '学分' in col_str:
                        credit_col = col
                        break
            
            if course_name_col is None or course_type_col is None:
                return Response({
                    'error': f'未找到必要的列。找到的列名：{list(df.columns)}',
                    'columns': list(df.columns)
                }, status=status.HTTP_400_BAD_REQUEST)
            
            print(f"课程名称列：{course_name_col}")
            print(f"课程性质列：{course_type_col}")
            print(f"学分列：{credit_col}")
            
            # 筛选课程：仅排除公共选修（保持与绩点计算一致）
            course_type_values = df[course_type_col].astype(str).str.strip()
            filtered_df = df[
                (course_type_values != '公共选修') &
                (~course_type_values.isin(['', 'nan', 'None', 'NaN']))
            ]

            # 获取课程名称和学分
            course_data = []

            for _, row in filtered_df.iterrows():
                course_name = str(row[course_name_col]).strip() if pd.notna(row[course_name_col]) else None
                if not course_name:
                    continue

                # 过滤掉体育课程
                if course_name.startswith('体育'):
                    continue

                # 统一所有英语课程和日语为外语
                if '英语' in course_name or course_name.startswith('日语'):
                    course_name = '外语'
                
                # 获取学分
                credit = None
                if credit_col is not None and pd.notna(row[credit_col]):
                    try:
                        credit = float(row[credit_col])
                    except:
                        credit = str(row[credit_col]).strip()
                
                course_data.append({
                    'name': course_name,
                    'credit': credit
                })
            
            # 去重并合并相同课程的学分
            unique_courses = {}
            for course in course_data:
                name = course['name']
                credit = course['credit']
                
                if name in unique_courses:
                    # 如果课程已存在，保留第一个有效学分
                    if unique_courses[name]['credit'] is None and credit is not None:
                        unique_courses[name]['credit'] = credit
                else:
                    unique_courses[name] = course
            
            # 转换为列表并排序
            final_courses = list(unique_courses.values())
            final_courses.sort(key=lambda x: x['name'])
            
            # 提取课程名称列表（为了兼容前端）
            course_names = [course['name'] for course in final_courses]
            
            return Response({
                'courses': course_names,
                'course_details': final_courses,  # 包含名称和学分的详细信息
                'total_count': len(final_courses),
                'message': f'找到{len(final_courses)}门可选课程'
            })
            
        except Exception as e:
            print(f"预览课程出错：{str(e)}")
            return Response({'error': f'处理文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def fill_template_courses(self, request):
        """
        将筛选的课程填充到模板表
        """
        try:
            template_file = request.FILES.get('template_file')
            score_file = request.FILES.get('score_file')
            fitness_file = request.FILES.get('fitness_file')  # 新增：体测成绩表
            selected_courses_json = request.data.get('selected_courses', '[]')
            custom_filename = request.data.get('custom_filename', '')  # 新增：自定义文件名
            
            if not template_file or not score_file:
                return Response({'error': '缺少文件参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 解析选择的课程
            try:
                selected_courses = json.loads(selected_courses_json)
            except:
                selected_courses = []
            
            if not selected_courses:
                return Response({'error': '请选择至少一门课程'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件
            template_excel = ExcelFile.objects.create(file=template_file, name=template_file.name)
            score_excel = ExcelFile.objects.create(file=score_file, name=score_file.name)
            
            template_path = template_excel.file.path
            score_path = score_excel.file.path
            
            # 如果有体测成绩表，也保存
            fitness_path = None
            if fitness_file:
                fitness_excel = ExcelFile.objects.create(file=fitness_file, name=fitness_file.name)
                fitness_path = fitness_excel.file.path
                print(f"体测成绩表文件路径: {fitness_path}")
            
            print(f"选择的课程：{selected_courses}")
            
            # 首先从成绩表中获取课程详细信息（包含学分和成绩）
            course_details_map = {}
            student_scores_map = {}  # 新增：存储学生成绩数据 {学号: {课程名: 成绩}}
            fitness_scores_map = {}  # 新增：存储学生体测成绩数据 {学号: 体测总分}
            
            # 读取成绩表获取学分信息和成绩数据
            df_header = pd.read_excel(score_path, nrows=5, header=None)
            header_row = 0
            for i in range(5):
                try:
                    test_df = pd.read_excel(score_path, header=i)
                    if '课程名称' in test_df.columns and '课程性质' in test_df.columns:
                        header_row = i
                        break
                    elif '课程' in str(test_df.columns).lower() and '性质' in str(test_df.columns).lower():
                        header_row = i
                        break
                except:
                    continue
            
            df = pd.read_excel(score_path, header=header_row)
            
            print(f"成绩表基本信息:")
            print(f"  数据形状: {df.shape}")
            print(f"  列名: {list(df.columns)}")
            print(f"  使用的header行: {header_row}")
            
            # 查找相关列
            course_name_col = None
            course_type_col = None
            credit_col = None
            student_id_col = df.columns[0]  # 直接使用第一列作为学号列
            score_col = None  # 新增：成绩列
            sports_score_col = None  # 新增：体育成绩列
            
            print(f"第一列(学号列): {student_id_col}")
            
            for col in df.columns:
                col_str = str(col).strip()
                if '课程名称' in col_str or col_str == '课程名称':
                    course_name_col = col
                elif '课程性质' in col_str or col_str == '课程性质':
                    course_type_col = col
                elif '学分' in col_str or col_str == '学分':
                    credit_col = col
                elif '折算成绩' in col_str or col_str == '折算成绩':
                    score_col = col
                elif '总评成绩' in col_str or col_str == '总评成绩' and score_col is None:
                    score_col = col
                elif '成绩' in col_str and '重修' not in col_str and '补考' not in col_str and score_col is None:
                    score_col = col
            
            # 查找体育成绩列（检查课程名称包含"体育"的记录对应的成绩）
            # 我们将通过筛选体育课程来获取体育成绩
            sports_student_scores = {}  # 存储学生的体育成绩 {学号: 体育成绩}
            
            # 模糊匹配
            if course_name_col is None:
                print("开始模糊匹配课程名称列...")
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    print(f"  检查列: {col} -> {col_str}")
                    if '课程' in col_str and '名' in col_str:
                        course_name_col = col
                        print(f"  匹配到课程名称列: {col}")
                        break
            
            if course_type_col is None:
                print("开始模糊匹配课程性质列...")
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    print(f"  检查列: {col} -> {col_str}")
                    if '性质' in col_str or '类型' in col_str:
                        course_type_col = col
                        print(f"  匹配到课程性质列: {col}")
                        break
            
            if credit_col is None:
                print("开始模糊匹配学分列...")
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    if '学分' in col_str:
                        credit_col = col
                        print(f"  匹配到学分列: {col}")
                        break
            
            if score_col is None:
                print("开始模糊匹配成绩列...")
                for col in df.columns:
                    col_str = str(col).strip().lower()
                    print(f"  检查列: {col} -> {col_str}")
                    if '折算成绩' in col_str:
                        score_col = col
                        print(f"  匹配到成绩列: {col}")
                        break
                    elif '总评成绩' in col_str or '总成绩' in col_str:
                        score_col = col
                        print(f"  匹配到成绩列: {col}")
                        break
                    elif '成绩' in col_str and '重修' not in col_str and '补考' not in col_str:
                        score_col = col
                        print(f"  匹配到成绩列: {col}")
                        break
            
            print(f"找到的列: 课程名称={course_name_col}, 学号={student_id_col}, 成绩={score_col}, 课程性质={course_type_col}")
            print(f"选中的课程列表: {selected_courses}")
            
            # 验证关键列是否存在
            missing_cols = []
            if course_name_col is None:
                missing_cols.append("课程名称")
            if course_type_col is None:
                missing_cols.append("课程性质")
            if score_col is None:
                missing_cols.append("成绩")
            
            if missing_cols:
                print(f"错误：缺少关键列: {missing_cols}")
                return Response({
                    'error': f'成绩表缺少必要的列: {missing_cols}。可用列: {list(df.columns)}',
                    'available_columns': list(df.columns)
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 构建课程详细信息映射和学生成绩映射
            if course_name_col and course_type_col:
                # 筛选课程：仅排除公共选修（保持与绩点计算一致）
                course_type_values = df[course_type_col].astype(str).str.strip()
                filtered_df = df[
                    (course_type_values != '公共选修') &
                    (~course_type_values.isin(['', 'nan', 'None', 'NaN']))
                ]
                print(f"原始数据行数: {len(df)}")
                print(f"筛选后的数据行数: {len(filtered_df)}")
                
                # 显示课程性质的所有值
                unique_course_types = df[course_type_col].unique()
                print(f"课程性质的所有值: {unique_course_types}")
                
                # 显示前几行数据样例
                if len(filtered_df) > 0:
                    print(f"筛选后的数据前3行:")
                    for i, (_, row) in enumerate(filtered_df.head(3).iterrows()):
                        student_id_raw = row[student_id_col]
                        course_name_raw = row[course_name_col]
                        course_type_raw = row[course_type_col]
                        score_raw = row[score_col] if score_col else "无成绩列"
                        print(f"  行{i+1}: 学号={student_id_raw}(类型:{type(student_id_raw)}), 课程={course_name_raw}, 性质={course_type_raw}, 成绩={score_raw}")
                else:
                    print("警告：筛选后没有数据！可能所有课程都是公共选修")
                
                # 统计每门课程的数量
                if len(filtered_df) > 0:
                    course_counts = filtered_df[course_name_col].value_counts()
                    print(f"筛选后的课程统计(前10门):")
                    for course, count in course_counts.head(10).items():
                        print(f"  {course}: {count}条记录")
                
                # 构建学生成绩映射
                records_processed = 0
                records_matched = 0
                
                for _, row in filtered_df.iterrows():
                    records_processed += 1
                    
                    course_name = str(row[course_name_col]).strip() if pd.notna(row[course_name_col]) else None
                    if not course_name:
                        continue
                    
                    # 处理体育成绩（独立于其他课程处理）
                    is_sports_course = course_name.startswith('体育')
                    
                    # 如果是体育课程，提取体育成绩
                    if is_sports_course and student_id_col is not None and score_col is not None:
                        # 处理学号
                        student_id_raw = row[student_id_col]
                        if pd.isna(student_id_raw):
                            continue
                            
                        # 统一学号格式处理
                        try:
                            if isinstance(student_id_raw, (int, float)):
                                student_id = str(int(student_id_raw))  # 去除小数点
                            else:
                                student_id = str(student_id_raw).strip()
                                if '.' in student_id and student_id.replace('.', '').isdigit():
                                    student_id = str(int(float(student_id)))
                        except:
                            student_id = str(student_id_raw).strip()
                        
                        # 处理体育成绩
                        sports_score = row[score_col] if pd.notna(row[score_col]) else None
                        
                        if student_id and sports_score is not None:
                            # 如果同一学生有多个体育成绩，取最高分
                            if student_id not in sports_student_scores or sports_score > sports_student_scores[student_id]:
                                sports_student_scores[student_id] = sports_score
                                print(f"记录体育成绩: 学号{student_id}, 课程{course_name}, 成绩{sports_score}")
                        
                        continue  # 体育课程不参与其他处理
                    
                    # 统一所有英语课程和日语为外语
                    original_course_name = course_name
                    if '英语' in course_name or course_name.startswith('日语'):
                        course_name = '外语'
                    
                    # 检查课程是否在选中列表中
                    course_in_selected = course_name in selected_courses
                    if records_processed <= 5:  # 只显示前5条的详细信息
                        print(f"处理记录{records_processed}: 课程'{original_course_name}' -> '{course_name}', 是否选中: {course_in_selected}")
                    
                    # 获取学分
                    credit = None
                    if credit_col is not None and pd.notna(row[credit_col]):
                        try:
                            credit = float(row[credit_col])
                        except:
                            credit = str(row[credit_col]).strip()
                    
                    # 构建课程详细信息映射
                    if course_name in selected_courses and course_name not in course_details_map:
                        course_details_map[course_name] = {
                            'name': course_name,
                            'credit': credit
                        }
                    
                    # 构建学生成绩映射 - 只有选中的课程才记录成绩
                    if student_id_col is not None and score_col is not None and course_name in selected_courses:
                        records_matched += 1
                        
                        # 处理学号 - 统一转换为字符串格式
                        student_id_raw = row[student_id_col]
                        if pd.isna(student_id_raw):
                            continue
                            
                        # 统一学号格式处理
                        try:
                            if isinstance(student_id_raw, (int, float)):
                                student_id = str(int(student_id_raw))  # 去除小数点
                            else:
                                student_id = str(student_id_raw).strip()
                                if '.' in student_id and student_id.replace('.', '').isdigit():
                                    student_id = str(int(float(student_id)))
                        except:
                            student_id = str(student_id_raw).strip()
                        
                        # 处理成绩
                        score = row[score_col] if pd.notna(row[score_col]) else None
                        
                        if student_id and score is not None:
                            if student_id not in student_scores_map:
                                student_scores_map[student_id] = {}
                            student_scores_map[student_id][course_name] = score
                            if records_matched <= 10:  # 只显示前10条成绩记录
                                print(f"记录成绩{records_matched}: 学号{student_id}(原始:{student_id_raw}), 原课程{original_course_name}, 统一课程{course_name}, 成绩{score}")
                    else:
                        # 记录未匹配的原因
                        if records_processed <= 5:
                            reasons = []
                            if score_col is None:
                                reasons.append("无成绩列")
                            if course_name not in selected_courses:
                                reasons.append("课程未选中")
                            print(f"  未记录原因: {', '.join(reasons)}")
                
                print(f"处理统计: 总记录{records_processed}条, 匹配记录{records_matched}条")
                print(f"体育成绩统计: 共找到{len(sports_student_scores)}个学生的体育成绩")
                
                # 显示前几个学生的体育成绩示例
                if sports_student_scores:
                    sample_sports = list(sports_student_scores.items())[:3]
                    for student_id, sports_score in sample_sports:
                        print(f"学生{student_id}的体育成绩: {sports_score}")
            
            # 新增：处理体测成绩表
            if fitness_path:
                print(f"开始处理体测成绩表: {fitness_path}")
                try:
                    # 读取体测成绩表
                    fitness_df = pd.read_excel(fitness_path)
                    print(f"体测成绩表基本信息:")
                    print(f"  数据形状: {fitness_df.shape}")
                    print(f"  列名: {list(fitness_df.columns)}")
                    
                    # 第一列是学号，O列是总分
                    student_id_col = fitness_df.columns[0]  # 第一列作为学号
                    total_score_col = None
                    
                    # 查找O列（总分列）
                    for col in fitness_df.columns:
                        if col == 'O' or str(col).strip() == 'O':
                            total_score_col = col
                            break
                        elif '总分' in str(col).strip():
                            total_score_col = col
                            break
                    
                    # 如果没找到O列，尝试按位置查找（第15列，索引14）
                    if total_score_col is None and len(fitness_df.columns) >= 15:
                        total_score_col = fitness_df.columns[14]  # O列是第15列
                        print(f"按位置查找到O列: {total_score_col}")
                    
                    if total_score_col is None:
                        print(f"警告：未找到O列（总分列），可用列: {list(fitness_df.columns)}")
                    else:
                        print(f"找到总分列: {total_score_col}")
                        
                        # 处理体测成绩数据
                        fitness_records_processed = 0
                        for _, row in fitness_df.iterrows():
                            fitness_records_processed += 1
                            
                            # 处理学号
                            student_id_raw = row[student_id_col]
                            if pd.isna(student_id_raw):
                                continue
                            
                            # 统一学号格式处理
                            try:
                                if isinstance(student_id_raw, (int, float)):
                                    student_id = str(int(student_id_raw))  # 去除小数点
                                else:
                                    student_id = str(student_id_raw).strip()
                                    if '.' in student_id and student_id.replace('.', '').isdigit():
                                        student_id = str(int(float(student_id)))
                            except:
                                student_id = str(student_id_raw).strip()
                            
                            # 处理体测总分
                            fitness_score = row[total_score_col] if pd.notna(row[total_score_col]) else None
                            
                            if student_id and fitness_score is not None:
                                fitness_scores_map[student_id] = fitness_score
                                if fitness_records_processed <= 10:  # 显示前10条记录
                                    print(f"记录体测成绩{fitness_records_processed}: 学号{student_id}(原始:{student_id_raw}), 体测总分{fitness_score}")
                        
                        print(f"体测成绩处理统计: 总记录{fitness_records_processed}条, 有效记录{len(fitness_scores_map)}条")
                        
                        # 显示前几个学生的体测成绩示例
                        if fitness_scores_map:
                            sample_fitness = list(fitness_scores_map.items())[:3]
                            for student_id, fitness_score in sample_fitness:
                                print(f"学生{student_id}的体测成绩: {fitness_score}")
                
                except Exception as fitness_error:
                    print(f"处理体测成绩表出错: {fitness_error}")
                    # 不影响主流程，继续执行
            
            print(f"课程详细信息映射：{course_details_map}")
            print(f"学生成绩映射总数：{len(student_scores_map)}")
            print(f"学生体育成绩映射总数：{len(sports_student_scores)}")
            print(f"学生体测成绩映射总数：{len(fitness_scores_map)}")
            
            # 显示前几个学生的成绩数据示例
            if student_scores_map:
                sample_students = list(student_scores_map.items())[:3]
                for student_id, courses in sample_students:
                    print(f"学生{student_id}的成绩: {courses}")
            else:
                print("警告：没有构建到任何学生成绩数据！")
                print(f"可能的原因:")
                print(f"1. 成绩列未找到: {score_col}")
                print(f"2. 选中课程: {selected_courses}")
                print(f"3. 数据是否正确筛选: 筛选后行数={len(filtered_df) if 'filtered_df' in locals() else 0}")
            
            # 加载模板文件
            from openpyxl import load_workbook
            wb = load_workbook(template_path)
            ws = wb.active
            
            # 从D5开始填充课程名称
            start_col = 4  # D列
            start_row = 5  # 第5行
            credit_row = 6  # 第6行填充学分
            student_start_row = 7  # B7开始是学号
            
            # 处理合并单元格
            merged_ranges = list(ws.merged_cells.ranges)
            
            # 填充课程名称到D5开始的列，同时填充学分到D6
            for i, course in enumerate(selected_courses):
                col_index = start_col + i
                # 将列索引转换为Excel列字母
                if col_index <= 26:
                    col_letter = chr(ord('A') + col_index - 1)
                else:
                    col_letter = f"{chr(ord('A') + (col_index - 1) // 26 - 1)}{chr(ord('A') + (col_index - 1) % 26)}"
                
                # 填充课程名称（D5行）
                course_cell_address = f"{col_letter}{start_row}"
                current_cell = ws[course_cell_address]
                
                # 如果是合并单元格，先解除合并
                for merged_range in merged_ranges[:]:  # 使用切片创建副本来避免迭代时修改列表
                    if current_cell.coordinate in merged_range:
                        print(f"解除合并单元格: {merged_range}")
                        ws.unmerge_cells(str(merged_range))
                        merged_ranges.remove(merged_range)
                        break
                
                # 填充课程名称
                try:
                    ws.cell(row=start_row, column=col_index, value=course)
                    print(f"填充课程 '{course}' 到 {col_letter}{start_row}")
                except Exception as cell_error:
                    print(f"写入课程名称单元格 {col_letter}{start_row} 时出错: {cell_error}")
                    # 尝试直接访问单元格
                    ws[course_cell_address].value = course
                    print(f"使用备用方法填充课程 '{course}' 到 {col_letter}{start_row}")
                
                # 填充学分（D6行）
                credit_cell_address = f"{col_letter}{credit_row}"
                credit_cell = ws[credit_cell_address]
                
                # 检查学分行是否有合并单元格
                for merged_range in merged_ranges[:]:
                    if credit_cell.coordinate in merged_range:
                        print(f"解除学分行合并单元格: {merged_range}")
                        ws.unmerge_cells(str(merged_range))
                        merged_ranges.remove(merged_range)
                        break
                
                # 获取课程对应的学分
                credit_value = "未知"  # 默认值
                if course in course_details_map and course_details_map[course]['credit'] is not None:
                    credit_value = course_details_map[course]['credit']
                
                # 填充学分
                try:
                    ws.cell(row=credit_row, column=col_index, value=credit_value)
                    print(f"填充学分 '{credit_value}' 到 {col_letter}{credit_row}")
                except Exception as cell_error:
                    print(f"写入学分单元格 {col_letter}{credit_row} 时出错: {cell_error}")
                    # 尝试直接访问单元格
                    ws[credit_cell_address].value = credit_value
                    print(f"使用备用方法填充学分 '{credit_value}' 到 {col_letter}{credit_row}")
            
            # 新增：填充学生成绩数据
            # 读取模板表中B列的学号（从B7开始）
            filled_scores_count = 0
            row_index = student_start_row
            
            while row_index <= ws.max_row:
                # 读取B列的学号
                student_id_cell = ws.cell(row=row_index, column=2)  # B列
                template_student_id_raw = student_id_cell.value
                
                if template_student_id_raw is None:
                    row_index += 1
                    continue
                
                # 统一学号格式处理（与成绩表处理逻辑完全相同）
                try:
                    if isinstance(template_student_id_raw, (int, float)):
                        template_student_id = str(int(template_student_id_raw))  # 去除小数点
                    else:
                        template_student_id = str(template_student_id_raw).strip()
                        if '.' in template_student_id and template_student_id.replace('.', '').isdigit():
                            template_student_id = str(int(float(template_student_id)))
                except:
                    template_student_id = str(template_student_id_raw).strip()
                
                if not template_student_id or template_student_id == 'None':
                    row_index += 1
                    continue
                
                print(f"处理模板表学号: {template_student_id}(原始:{template_student_id_raw}, 类型:{type(template_student_id_raw)}) (第{row_index}行)")
                
                # 查找成绩表中对应的学号
                found_student = False
                if template_student_id in student_scores_map:
                    found_student = True
                    course_scores = student_scores_map[template_student_id]
                    print(f"找到匹配学号: {template_student_id}, 课程成绩: {course_scores}")
                    
                    # 为每门选择的课程填充成绩
                    for course_index, course in enumerate(selected_courses):
                        col_index = start_col + course_index
                        
                        if course in course_scores:
                            score_value = course_scores[course]
                            try:
                                ws.cell(row=row_index, column=col_index, value=score_value)
                                print(f"填充成绩: 学号{template_student_id}, 课程{course}, 成绩{score_value} -> 第{row_index}行第{col_index}列")
                                filled_scores_count += 1
                            except Exception as e:
                                print(f"填充成绩失败: {e}")
                        else:
                            print(f"学号{template_student_id}没有{course}课程的成绩")
                
                if not found_student:
                    print(f"未找到学号 {template_student_id} 的成绩数据")
                    # 显示成绩表中存在的学号样例，帮助调试
                    available_ids = list(student_scores_map.keys())[:5]
                    print(f"成绩表中的学号示例: {available_ids}")
                    
                    # 尝试模糊匹配
                    similar_ids = [sid for sid in student_scores_map.keys() if template_student_id in sid or sid in template_student_id]
                    if similar_ids:
                        print(f"可能相似的学号: {similar_ids}")
                
                row_index += 1
            
            print(f"总共填充了 {filled_scores_count} 个成绩")
            
            # 新增：添加专业理论平均分列和排名列
            if selected_courses:
                # 计算最后一门课程的列索引
                last_course_col_index = start_col + len(selected_courses) - 1
                avg_col_index = last_course_col_index + 1  # 平均分列
                rank_col_index = avg_col_index + 1  # 排名列
                sports_col_index = rank_col_index + 1  # 体育成绩列（在排名列右侧）
                fitness_col_index = sports_col_index + 1  # 体测成绩列（在体育成绩右侧）
                
                # 将列索引转换为Excel列字母
                def col_index_to_letter(col_idx):
                    if col_idx <= 26:
                        return chr(ord('A') + col_idx - 1)
                    else:
                        return f"{chr(ord('A') + (col_idx - 1) // 26 - 1)}{chr(ord('A') + (col_idx - 1) % 26)}"
                
                start_col_letter = col_index_to_letter(start_col)
                last_course_col_letter = col_index_to_letter(last_course_col_index)
                avg_col_letter = col_index_to_letter(avg_col_index)
                rank_col_letter = col_index_to_letter(rank_col_index)
                sports_col_letter = col_index_to_letter(sports_col_index)
                fitness_col_letter = col_index_to_letter(fitness_col_index)
                
                print(f"列字母映射: 开始={start_col_letter}, 结束={last_course_col_letter}, 平均分={avg_col_letter}, 排名={rank_col_letter}, 体育={sports_col_letter}, 体测={fitness_col_letter}")
                
                # 填充专业理论平均分标题（第5行）
                try:
                    ws.cell(row=start_row, column=avg_col_index, value="专业理论平均分")
                    print(f"填充专业理论平均分标题到 {avg_col_letter}{start_row}")
                except Exception as e:
                    print(f"填充平均分标题失败: {e}")
                
                # 填充排名标题（第5行）
                try:
                    ws.cell(row=start_row, column=rank_col_index, value="排名")
                    print(f"填充排名标题到 {rank_col_letter}{start_row}")
                except Exception as e:
                    print(f"填充排名标题失败: {e}")
                
                # 填充体育成绩标题（第5行）
                try:
                    ws.cell(row=start_row, column=sports_col_index, value="体育成绩")
                    print(f"填充体育成绩标题到 {sports_col_letter}{start_row}")
                except Exception as e:
                    print(f"填充体育成绩标题失败: {e}")
                
                # 填充体测成绩标题（第5行）
                try:
                    ws.cell(row=start_row, column=fitness_col_index, value="体测成绩")
                    print(f"填充体测成绩标题到 {fitness_col_letter}{start_row}")
                except Exception as e:
                    print(f"填充体测成绩标题失败: {e}")
                
                # 填充"分数"、"排名"、"成绩"和"总分"到第6行
                try:
                    ws.cell(row=credit_row, column=avg_col_index, value="分数")
                    ws.cell(row=credit_row, column=rank_col_index, value="排名")
                    ws.cell(row=credit_row, column=sports_col_index, value="成绩")
                    ws.cell(row=credit_row, column=fitness_col_index, value="总分")
                    print(f"填充分数/排名/成绩/总分标签到第{credit_row}行")
                except Exception as e:
                    print(f"填充分数/排名/成绩/总分标签失败: {e}")
                
                # 为每个学生行添加平均分公式、排名公式、体育成绩和体测成绩
                row_index = student_start_row
                student_rows = []  # 记录有学生数据的行
                sports_filled_count = 0  # 体育成绩填充计数
                fitness_filled_count = 0  # 体测成绩填充计数
                
                while row_index <= ws.max_row:
                    student_id_cell = ws.cell(row=row_index, column=2)  # B列
                    if student_id_cell.value is None:
                        row_index += 1
                        continue
                    
                    student_rows.append(row_index)
                    
                    # 获取学号用于体育成绩和体测成绩查找
                    template_student_id_raw = student_id_cell.value
                    
                    # 统一学号格式处理（与成绩表处理逻辑完全相同）
                    try:
                        if isinstance(template_student_id_raw, (int, float)):
                            template_student_id = str(int(template_student_id_raw))  # 去除小数点
                        else:
                            template_student_id = str(template_student_id_raw).strip()
                            if '.' in template_student_id and template_student_id.replace('.', '').isdigit():
                                template_student_id = str(int(float(template_student_id)))
                    except:
                        template_student_id = str(template_student_id_raw).strip()
                    
                    # 构建动态的加权平均分公式
                    # =SUMPRODUCT(D9:N9*$D$6:$N$6*(D9:N9<>""))/SUMPRODUCT($D$6:$N$6*(D9:N9<>""))
                    score_range = f"{start_col_letter}{row_index}:{last_course_col_letter}{row_index}"
                    credit_range = f"${start_col_letter}${credit_row}:${last_course_col_letter}${credit_row}"
                    
                    avg_formula = f'=SUMPRODUCT({score_range}*{credit_range}*({score_range}<>""))/SUMPRODUCT({credit_range}*({score_range}<>""))'
                    
                    try:
                        ws.cell(row=row_index, column=avg_col_index, value=avg_formula)
                        print(f"填充平均分公式到 {avg_col_letter}{row_index}: {avg_formula}")
                    except Exception as e:
                        print(f"填充平均分公式失败: {e}")
                    
                    # 填充体育成绩
                    if template_student_id and template_student_id in sports_student_scores:
                        sports_score = sports_student_scores[template_student_id]
                        try:
                            ws.cell(row=row_index, column=sports_col_index, value=sports_score)
                            print(f"填充体育成绩: 学号{template_student_id}, 成绩{sports_score} -> {sports_col_letter}{row_index}")
                            sports_filled_count += 1
                        except Exception as e:
                            print(f"填充体育成绩失败: {e}")
                    else:
                        print(f"未找到学号{template_student_id}的体育成绩")
                    
                    # 填充体测成绩
                    if template_student_id and template_student_id in fitness_scores_map:
                        fitness_score = fitness_scores_map[template_student_id]
                        try:
                            ws.cell(row=row_index, column=fitness_col_index, value=fitness_score)
                            print(f"填充体测成绩: 学号{template_student_id}, 总分{fitness_score} -> {fitness_col_letter}{row_index}")
                            fitness_filled_count += 1
                        except Exception as e:
                            print(f"填充体测成绩失败: {e}")
                    else:
                        print(f"未找到学号{template_student_id}的体测成绩")
                    
                    row_index += 1
                
                # 为每个学生行添加排名公式
                for row_idx in student_rows:
                    # 构建排名公式：=RANK(平均分, 所有平均分范围, 0)  0表示降序排列
                    current_avg_cell = f"{avg_col_letter}{row_idx}"
                    avg_range_start = f"{avg_col_letter}{student_start_row}"
                    avg_range_end = f"{avg_col_letter}{student_rows[-1]}"  # 最后一个学生行
                    avg_range = f"${avg_range_start}:${avg_range_end}"
                    
                    rank_formula = f'=RANK({current_avg_cell},{avg_range},0)'
                    
                    try:
                        ws.cell(row=row_idx, column=rank_col_index, value=rank_formula)
                        print(f"填充排名公式到 {rank_col_letter}{row_idx}: {rank_formula}")
                    except Exception as e:
                        print(f"填充排名公式失败: {e}")
                
                print(f"成功添加专业理论平均分、排名、体育成绩和体测成绩列，共处理{len(student_rows)}个学生")
                print(f"体育成绩填充数量: {sports_filled_count}")
                print(f"体测成绩填充数量: {fitness_filled_count}")
            
            # 新增：检测不及格成绩并标红学号和姓名
            print("开始检测不及格成绩...")
            failed_students = set()  # 存储不及格学生的学号
            
            # 检测专业课程成绩
            row_index = student_start_row
            while row_index <= ws.max_row:
                student_id_cell = ws.cell(row=row_index, column=2)  # B列
                template_student_id_raw = student_id_cell.value
                
                if template_student_id_raw is None:
                    row_index += 1
                    continue
                
                # 统一学号格式处理
                try:
                    if isinstance(template_student_id_raw, (int, float)):
                        template_student_id = str(int(template_student_id_raw))
                    else:
                        template_student_id = str(template_student_id_raw).strip()
                        if '.' in template_student_id and template_student_id.replace('.', '').isdigit():
                            template_student_id = str(int(float(template_student_id)))
                except:
                    template_student_id = str(template_student_id_raw).strip()
                
                if not template_student_id or template_student_id == 'None':
                    row_index += 1
                    continue
                
                # 检查专业课程成绩是否有不及格
                has_failed = False
                
                # 检查所有选中课程的成绩
                for course_index, course in enumerate(selected_courses):
                    col_index = start_col + course_index
                    score_cell = ws.cell(row=row_index, column=col_index)
                    score_value = score_cell.value
                    
                    if score_value is not None:
                        try:
                            score_float = float(score_value)
                            if score_float < 60:
                                has_failed = True
                                print(f"发现不及格: 学号{template_student_id}, 课程{course}, 成绩{score_float}")
                                break
                        except (ValueError, TypeError):
                            # 如果成绩不是数字，跳过
                            continue
                
                # 检查体育成绩（如果存在）
                if not has_failed and 'sports_col_index' in locals():
                    try:
                        sports_cell = ws.cell(row=row_index, column=sports_col_index)
                        sports_value = sports_cell.value
                        if sports_value is not None:
                            try:
                                sports_float = float(sports_value)
                                if sports_float < 60:
                                    has_failed = True
                                    print(f"发现体育不及格: 学号{template_student_id}, 体育成绩{sports_float}")
                            except (ValueError, TypeError):
                                pass
                    except:
                        pass
                
                # 检查体测成绩（如果存在）
                if not has_failed and 'fitness_col_index' in locals():
                    try:
                        fitness_cell = ws.cell(row=row_index, column=fitness_col_index)
                        fitness_value = fitness_cell.value
                        if fitness_value is not None:
                            try:
                                fitness_float = float(fitness_value)
                                if fitness_float < 60:
                                    has_failed = True
                                    print(f"发现体测不及格: 学号{template_student_id}, 体测成绩{fitness_float}")
                            except (ValueError, TypeError):
                                pass
                    except:
                        pass
                
                if has_failed:
                    failed_students.add(template_student_id)
                
                row_index += 1
            
            # 对不及格学生的学号和姓名进行标红处理
            if failed_students:
                print(f"需要标红的学生数量: {len(failed_students)}")
                
                # 创建浅红色填充和深红色文本样式
                light_red_fill = PatternFill(start_color="FFFFCCCC", end_color="FFFFCCCC", fill_type="solid")  # 浅红色背景
                student_id_font = Font(name="宋体", color="00000000", size=10)  # 学号列：宋体黑色10号字体
                name_font = Font(name="宋体", color="00000000", size=12)  # 姓名列：宋体黑色12号字体
                
                row_index = student_start_row
                marked_count = 0
                
                while row_index <= ws.max_row:
                    student_id_cell = ws.cell(row=row_index, column=2)  # B列
                    template_student_id_raw = student_id_cell.value
                    
                    if template_student_id_raw is None:
                        row_index += 1
                        continue
                    
                    # 统一学号格式处理
                    try:
                        if isinstance(template_student_id_raw, (int, float)):
                            template_student_id = str(int(template_student_id_raw))
                        else:
                            template_student_id = str(template_student_id_raw).strip()
                            if '.' in template_student_id and template_student_id.replace('.', '').isdigit():
                                template_student_id = str(int(float(template_student_id)))
                    except:
                        template_student_id = str(template_student_id_raw).strip()
                    
                    if template_student_id in failed_students:
                        # 标红学号列（B列）- 10号字体
                        student_id_cell.fill = light_red_fill
                        student_id_cell.font = student_id_font
                        
                        # 标红姓名列（C列）- 12号字体
                        name_cell = ws.cell(row=row_index, column=3)
                        name_cell.fill = light_red_fill
                        name_cell.font = name_font
                        
                        marked_count += 1
                        print(f"标红学生: 学号{template_student_id}, 行{row_index}")
                    
                    row_index += 1
                
                print(f"完成标红处理，共标红{marked_count}个学生")
            else:
                print("没有发现不及格学生")
            
            # 强制Excel重新计算所有公式
            wb.calculation.calcMode = 'automatic'

            # 保存到内存中
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            
            # 将Excel文件转换为Base64编码的字符串
            import base64
            excel_base64 = base64.b64encode(output.getvalue()).decode('utf-8')
            
            # 确定最终文件名
            if custom_filename and custom_filename.strip():
                # 如果用户提供了自定义文件名，使用它
                final_filename = custom_filename.strip()
                if not final_filename.endswith('.xlsx'):
                    final_filename += '.xlsx'
            else:
                # 使用默认文件名
                final_filename = f'填充课程和成绩_{template_file.name}'
            
            return Response({
                'excel_file': excel_base64,
                'filename': final_filename,
                'course_count': len(selected_courses),
                'courses': selected_courses,
                'filled_scores_count': filled_scores_count,
                'sports_filled_count': sports_filled_count if 'sports_filled_count' in locals() else 0,
                'fitness_filled_count': fitness_filled_count if 'fitness_filled_count' in locals() else 0,
                'failed_students_count': len(failed_students) if 'failed_students' in locals() else 0,
                'message': f'成功填充了{len(selected_courses)}门课程到模板表，填充了{filled_scores_count}个成绩数据和{sports_filled_count if "sports_filled_count" in locals() else 0}个体育成绩和{fitness_filled_count if "fitness_filled_count" in locals() else 0}个体测成绩。{f"标红了{len(failed_students)}个不及格学生" if "failed_students" in locals() and failed_students else "未发现不及格学生"}'
            })
            
        except Exception as e:
            print(f"填充课程出错：{str(e)}")
            return Response({'error': f'处理文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def analyze_excel_format(self, request):
        """
        分析Excel文件的格式结构，特别是前几行的布局和合并单元格
        """
        try:
            file = request.FILES.get('file')
            
            if not file:
                return Response({'error': '缺少文件参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 保存上传的文件
            excel_file = ExcelFile.objects.create(file=file, name=file.name)
            file_path = excel_file.file.path
            
            # 使用openpyxl读取文件
            from openpyxl import load_workbook
            wb = load_workbook(file_path)
            ws = wb.active
            
            # 分析前10行的结构
            analysis_result = {
                'filename': file.name,
                'sheet_name': ws.title,
                'max_row': ws.max_row,
                'max_column': ws.max_column,
                'merged_cells': [],
                'cell_data': [],
                'structure_analysis': {}
            }
            
            # 获取合并单元格信息
            for merged_range in ws.merged_cells.ranges:
                analysis_result['merged_cells'].append({
                    'range': str(merged_range),
                    'min_row': merged_range.min_row,
                    'max_row': merged_range.max_row,
                    'min_col': merged_range.min_col,
                    'max_col': merged_range.max_col,
                    'span_cols': merged_range.max_col - merged_range.min_col + 1,
                    'span_rows': merged_range.max_row - merged_range.min_row + 1
                })
            
            # 读取前10行数据
            for row in range(1, min(11, ws.max_row + 1)):
                row_data = {}
                for col in range(1, min(21, ws.max_column + 1)):  # 前20列
                    cell = ws.cell(row=row, column=col)
                    col_letter = cell.column_letter
                    
                    row_data[col_letter] = {
                        'value': cell.value,
                        'data_type': str(type(cell.value).__name__),
                        'coordinate': cell.coordinate,
                        'has_border': bool(cell.border and any([
                            cell.border.left.style, cell.border.right.style,
                            cell.border.top.style, cell.border.bottom.style
                        ])),
                        'has_fill': bool(cell.fill and cell.fill.fill_type and cell.fill.fill_type != 'none'),
                        'font_bold': bool(cell.font and cell.font.bold),
                        'is_merged': any(cell.coordinate in merged_range for merged_range in ws.merged_cells.ranges)
                    }
                
                analysis_result['cell_data'].append({
                    'row': row,
                    'data': row_data
                })
            
            # 结构分析
            # 寻找可能的表头行
            header_candidates = []
            for row_idx, row_info in enumerate(analysis_result['cell_data'], 1):
                non_empty_cells = sum(1 for cell in row_info['data'].values() if cell['value'] is not None)
                if non_empty_cells >= 3:  # 至少3个非空单元格
                    header_candidates.append({
                        'row': row_idx,
                        'non_empty_count': non_empty_cells,
                        'values': [str(cell['value']) for cell in row_info['data'].values() if cell['value'] is not None]
                    })
            
            analysis_result['structure_analysis']['header_candidates'] = header_candidates
            
            # 寻找关键列
            key_columns = {}
            for row_info in analysis_result['cell_data']:
                for col_letter, cell_info in row_info['data'].items():
                    if cell_info['value']:
                        value_str = str(cell_info['value']).strip()
                        if '专业理论平均分' in value_str:
                            key_columns['theory_avg'] = {'column': col_letter, 'row': row_info['row'], 'value': value_str}
                        elif '体育' in value_str:
                            key_columns['sports'] = {'column': col_letter, 'row': row_info['row'], 'value': value_str}
                        elif '课程名称' in value_str:
                            key_columns['course_name'] = {'column': col_letter, 'row': row_info['row'], 'value': value_str}
                        elif '课程性质' in value_str:
                            key_columns['course_type'] = {'column': col_letter, 'row': row_info['row'], 'value': value_str}
            
            analysis_result['structure_analysis']['key_columns'] = key_columns
            
            return Response(analysis_result)
            
        except Exception as e:
            print(f"分析Excel格式出错：{str(e)}")
            return Response({'error': f'分析文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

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

class GpaCalculateViewSet(viewsets.ViewSet):
    parser_classes = [MultiPartParser, FormParser]

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def calculate_gpa(self, request):
        """
        绩点计算功能：从成绩表提取必修课程数据，填入绩点模版
        """
        try:
            workbook_file = request.FILES.get('workbook_file')
            template_file = request.FILES.get('template_file')

            if not all([workbook_file, template_file]):
                return Response({'error': '请上传成绩表和绩点模版文件'}, status=status.HTTP_400_BAD_REQUEST)

            # 保存上传的文件
            workbook_excel = ExcelFile.objects.create(file=workbook_file, name=workbook_file.name)
            template_excel = ExcelFile.objects.create(file=template_file, name=template_file.name)

            workbook_path = workbook_excel.file.path
            template_path = template_excel.file.path

            print(f"工作簿文件: {workbook_path}")
            print(f"模版文件: {template_path}")

            # 读取工作簿文件，查找必修课程数据
            workbook_data = self._read_workbook_file(workbook_path)
            if workbook_data is None:
                return Response({'error': '无法读取工作簿文件或找不到必修课程数据'}, status=status.HTTP_400_BAD_REQUEST)

            # 加载模版文件
            from openpyxl import load_workbook
            template_wb = load_workbook(template_path)
            template_ws = template_wb.active

            # 填充数据到模版
            self._fill_gpa_template(template_ws, workbook_data)

            # 保存到内存
            output = io.BytesIO()
            template_wb.save(output)
            output.seek(0)

            # 转换为Base64
            import base64
            excel_base64 = base64.b64encode(output.getvalue()).decode('utf-8')

            return Response({
                'excel_file': excel_base64,
                'filename': f'绩点计算结果_{template_file.name}',
                'course_count': len(workbook_data['unique_courses']),
                'student_count': len(workbook_data['student_courses']),
                'message': f'成功处理{len(workbook_data["unique_courses"])}门必修课程，{len(workbook_data["student_courses"])}个学生的绩点数据'
            })

        except Exception as e:
            print(f"绩点计算出错：{str(e)}")
            return Response({'error': f'处理文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _read_workbook_file(self, file_path):
        """
        读取工作簿文件，提取必修课程的课程名、学分、绩点数据
        根据分析，成绩表的结构：
        第1行: 学号,姓名,课程名称,学分,总评成绩,折算成绩,补考成绩,重修成绩,绩点,课程性质...
        """
        try:
            # 直接读取，第1行作为表头
            df = pd.read_excel(file_path, header=0)
            print(f"工作簿文件列名: {list(df.columns)}")
            print(f"数据形状: {df.shape}")

            # 根据实际列名进行精确匹配
            course_name_col = '课程名称'
            credit_col = '学分'
            gpa_col = '绩点'
            course_type_col = '课程性质'
            student_id_col = '学号'

            # 验证关键列是否存在
            required_columns = [course_name_col, credit_col, gpa_col, course_type_col, student_id_col]
            missing_columns = [col for col in required_columns if col not in df.columns]

            if missing_columns:
                print(f"缺少必要的列: {missing_columns}")
                print(f"可用列: {list(df.columns)}")
                return None

            print(f"找到关键列: 课程名称={course_name_col}, 学分={credit_col}, 绩点={gpa_col}")

            # 筛选必修课程并按学生分组
            student_courses = {}  # {学号: {课程名称: 课程数据}}
            unique_courses = set()  # 去重的课程名称

            for _, row in df.iterrows():
                course_name = str(row[course_name_col]).strip() if pd.notna(row[course_name_col]) else None
                credit = row[credit_col] if pd.notna(row[credit_col]) else None
                gpa = row[gpa_col] if pd.notna(row[gpa_col]) else None
                course_type = str(row[course_type_col]).strip() if pd.notna(row[course_type_col]) else ''
                student_id = str(row[student_id_col]).strip() if pd.notna(row[student_id_col]) else None

                if not course_type:
                    continue

                if course_type == '公共选修':
                    continue

                if not course_name or course_name in ['nan', 'None'] or not student_id:
                    continue

                # 归类体育课程
                normalized_course_name = '体育' if course_name and '体育' in course_name else course_name

                try:
                    credit_float = float(credit)
                    gpa_float = float(gpa)

                    if student_id not in student_courses:
                        student_courses[student_id] = {}

                    if normalized_course_name not in student_courses[student_id]:
                        student_courses[student_id][normalized_course_name] = {
                            'course_name': normalized_course_name,
                            'credit': credit_float,
                            'gpa': gpa_float
                        }
                    else:
                        existing_course = student_courses[student_id][normalized_course_name]

                        # 体育课合并时保留更高的绩点，其他课程则保留最新绩点
                        if normalized_course_name == '体育':
                            if gpa_float > existing_course['gpa']:
                                existing_course['gpa'] = gpa_float
                            if credit_float and credit_float > 0:
                                existing_course['credit'] = credit_float
                        else:
                            existing_course['gpa'] = gpa_float
                            if credit_float and credit_float > 0:
                                existing_course['credit'] = credit_float

                    unique_courses.add(normalized_course_name)

                except (ValueError, TypeError):
                    continue

            print(f"找到{len(student_courses)}个学生的必修课程数据")
            print(f"找到{len(unique_courses)}门不同的必修课程")

            # 显示课程列表
            print("必修课程列表:")
            for i, course in enumerate(sorted(unique_courses)):
                print(f"  {i+1}. {course}")

            # 确保课程列表是排序的
            unique_courses = sorted(list(unique_courses))

            # 将学生课程字典转换为列表结构供后续处理
            student_courses_list = {
                student_id: list(courses.values()) for student_id, courses in student_courses.items()
            }

            # 显示学生数据示例
            sample_students = list(student_courses_list.keys())[:3]
            for student_id in sample_students:
                courses = student_courses_list[student_id]
                print(f"学生 {student_id} 的课程数量: {len(courses)}")

            # 返回结构化数据
            return {
                'student_courses': student_courses_list,
                'unique_courses': list(unique_courses)
            }

        except Exception as e:
            print(f"读取工作簿文件失败: {e}")
            return None

    def _fill_gpa_template(self, worksheet, course_data):
        """
        将课程数据填入绩点模版
        根据分析，绩点模版的结构：
        第1行: 学号,姓名,,专业理论平均分,
        第2行: 学分数,,,分数,排名
        学生数据从第3行开始

        需求：姓名右侧到专业理论课平均分列之间填必修课课程名，
        动态插入列来容纳所有必修课程
        """
        try:
            student_courses = course_data['student_courses']
            unique_courses = course_data['unique_courses']

            print(f"开始填充模版，共{len(unique_courses)}门课程，{len(student_courses)}个学生")

            # 首先处理合并单元格问题
            print("检查并解除合并单元格...")
            merged_ranges = list(worksheet.merged_cells.ranges)
            for merged_range in merged_ranges:
                print(f"发现合并单元格: {merged_range}")
                worksheet.unmerge_cells(str(merged_range))
            print(f"已解除{len(merged_ranges)}个合并单元格")

            # 找到"专业理论平均分"列的位置
            theory_avg_col = None
            for col in range(1, worksheet.max_column + 1):
                cell_value = worksheet.cell(row=1, column=col).value
                if cell_value and '专业理论平均分' in str(cell_value):
                    theory_avg_col = col
                    break

            if not theory_avg_col:
                print("未找到专业理论平均分列，使用默认位置")
                theory_avg_col = 4

            print(f"找到专业理论平均分列在第{theory_avg_col}列")

            # 计算需要插入的列数
            courses_to_fill = unique_courses
            courses_needed = len(courses_to_fill)
            start_col = 3  # 从C列开始填充课程

            # 绩点模版对课程名称和学分行的背景色要求
            course_title_fill = PatternFill(start_color="FFD9E2F3", end_color="FFD9E2F3", fill_type="solid")
            course_credit_fill = PatternFill(start_color="FFFFFF00", end_color="FFFFFF00", fill_type="solid")

            # 当前"专业理论平均分"和"姓名"之间的可用列数
            available_cols = theory_avg_col - start_col
            cols_to_insert = max(0, courses_needed - available_cols)

            print(f"需要填充{courses_needed}门课程，当前可用{available_cols}列，需要插入{cols_to_insert}列")

            # 如果需要插入列，在"专业理论平均分"列之前插入
            if cols_to_insert > 0:
                print(f"在第{theory_avg_col}列之前插入{cols_to_insert}列")
                for _ in range(cols_to_insert):
                    worksheet.insert_cols(theory_avg_col)
                # 更新"专业理论平均分"列的位置
                theory_avg_col += cols_to_insert

            # 填充课程名称到第1行（从C列开始）
            print(f"开始填充{len(courses_to_fill)}门课程:")
            for i, course_name in enumerate(courses_to_fill):
                col_index = start_col + i
                course_cell = worksheet.cell(row=1, column=col_index)
                course_cell.value = course_name
                course_cell.fill = course_title_fill
                print(f"  {i+1}. 填充课程名 '{course_name}' 到第1行第{col_index}列")

            # 为每门课程计算平均学分并填充到第2行
            course_credits = {}
            for student_id, courses in student_courses.items():
                for course in courses:
                    course_name = course['course_name']
                    if course_name not in course_credits:
                        course_credits[course_name] = []
                    course_credits[course_name].append(course['credit'])

            print(f"开始填充学分:")
            for i, course_name in enumerate(courses_to_fill):
                col_index = start_col + i
                credit_cell = worksheet.cell(row=2, column=col_index)
                credit_cell.fill = course_credit_fill
                if course_name in course_credits:
                    # 使用该课程的第一个学分值（通常每门课学分是固定的）
                    credit_value = course_credits[course_name][0]
                    credit_cell.value = credit_value
                    print(f"  {i+1}. 填充课程 '{course_name}' 的学分 {credit_value} 到第2行第{col_index}列")
                else:
                    credit_cell.value = ''
                    print(f"  {i+1}. 警告: 课程 '{course_name}' 没有学分信息")

            # 填充学生绩点数据（从第3行开始）
            filled_count = 0
            missing_count = 0
            student_start_row = 3

            row_index = student_start_row
            while row_index <= worksheet.max_row:
                # 读取模版中的学号
                student_id_cell = worksheet.cell(row=row_index, column=1)  # A列
                template_student_id = str(student_id_cell.value).strip() if student_id_cell.value else None

                if not template_student_id or template_student_id == 'None':
                    row_index += 1
                    continue

                print(f"处理学生: {template_student_id} (第{row_index}行)")

                # 查找该学生在工作簿中的课程数据
                if template_student_id in student_courses:
                    student_course_list = student_courses[template_student_id]

                    # 为每门要填充的课程查找该学生的绩点
                    for i, course_name in enumerate(courses_to_fill):
                        col_index = start_col + i

                        # 在该学生的课程列表中查找这门课程
                        course_gpa = None
                        for course in student_course_list:
                            if course['course_name'] == course_name:
                                course_gpa = course['gpa']
                                break

                        if course_gpa is not None:
                            worksheet.cell(row=row_index, column=col_index, value=course_gpa)
                            filled_count += 1
                        else:
                            # 如果学生没有这门课的绩点，填入空值
                            worksheet.cell(row=row_index, column=col_index, value='')
                            missing_count += 1

                    print(f"学生 {template_student_id}: 填充了{len([c for c in student_course_list])}门课程的绩点")
                else:
                    print(f"在工作簿中未找到学生 {template_student_id} 的数据")
                    # 为该学生的所有课程列填入空值
                    for i in range(len(courses_to_fill)):
                        col_index = start_col + i
                        worksheet.cell(row=row_index, column=col_index, value='')

                row_index += 1

            # 填充专业理论平均分公式到学生成绩行
            print("开始填充专业理论平均分公式...")

            # 计算实际的课程数据范围
            course_start_col = 3  # C列开始
            course_end_col = course_start_col + len(courses_to_fill) - 1  # 最后一门课程的列

            # 将列索引转换为Excel列字母
            def col_index_to_letter(col_idx):
                if col_idx <= 26:
                    return chr(ord('A') + col_idx - 1)
                else:
                    # 处理超过Z列的情况 (AA, AB, etc.)
                    first_letter = chr(ord('A') + (col_idx - 1) // 26 - 1)
                    second_letter = chr(ord('A') + (col_idx - 1) % 26)
                    return first_letter + second_letter

            course_start_letter = col_index_to_letter(course_start_col)
            course_end_letter = col_index_to_letter(course_end_col)

            print(f"课程数据范围: {course_start_letter}列到{course_end_letter}列 (第{course_start_col}列到第{course_end_col}列)")
            print(f"专业理论平均分列: 第{theory_avg_col}列")

            # 为每个学生行添加动态的加权平均分公式
            formula_count = 0
            student_rows = []
            for row in range(3, worksheet.max_row + 1):  # 从第3行开始
                student_id_cell = worksheet.cell(row=row, column=1)
                if student_id_cell.value:
                    student_rows.append(row)
                    # 构建动态的加权平均分公式
                    # =SUMPRODUCT(C3:O3*$C$2:$O$2*(C3:O3<>""))/SUMPRODUCT($C$2:$O$2*(C3:O3<>""))
                    score_range = f"{course_start_letter}{row}:{course_end_letter}{row}"
                    credit_range = f"${course_start_letter}$2:${course_end_letter}$2"  # 第2行是学分

                    formula = f'=SUMPRODUCT({score_range}*{credit_range}*({score_range}<>""))/SUMPRODUCT({credit_range}*({score_range}<>""))'

                    # 填充到专业理论平均分列
                    worksheet.cell(row=row, column=theory_avg_col, value=formula)
                    formula_count += 1

                    if formula_count <= 3:  # 只显示前3个学生的公式示例
                        print(f"  第{row}行学生公式: {formula}")

            print(f"已为{formula_count}个学生添加专业理论平均分公式")
            print(f"公式格式: =SUMPRODUCT(成绩范围*学分范围*(成绩范围<>\"\"))/SUMPRODUCT(学分范围*(成绩范围<>\"\"))")
            print(f"填充完成: 成功填充 {filled_count} 个绩点数据，缺失 {missing_count} 个数据")
            print(f"最终工作表列数: {worksheet.max_column}")

            ranking_col = None
            for col in range(1, worksheet.max_column + 1):
                header_values = [worksheet.cell(row=row_idx, column=col).value for row_idx in (1, 2) if row_idx <= worksheet.max_row]
                if any(value and '排名' in str(value) for value in header_values):
                    ranking_col = col
                    break

            if ranking_col and student_rows:
                avg_col_letter = col_index_to_letter(theory_avg_col)
                avg_range = f"${avg_col_letter}${student_rows[0]}:${avg_col_letter}${student_rows[-1]}"
                for row in student_rows:
                    rank_formula = f"=RANK({avg_col_letter}{row},{avg_range},0)"
                    worksheet.cell(row=row, column=ranking_col, value=rank_formula)
                print(f"已为{len(student_rows)}个学生填充排名公式，排名列在第{ranking_col}列")
            else:
                print("未找到排名列或没有学生数据，无法填充排名公式")

            # 合并姓名列的前两行单元格
            name_col = None
            for col in range(1, worksheet.max_column + 1):
                if worksheet.cell(row=1, column=col).value == '姓名':
                    name_col = col
                    break

            if name_col:
                worksheet.cell(row=2, column=name_col, value=None)
                worksheet.merge_cells(start_row=1, start_column=name_col, end_row=2, end_column=name_col)
                print(f"已合并姓名列: 第{name_col}列的第1-2行")
            else:
                print("未找到姓名列，跳过姓名单元格合并")

            # 合并专业理论平均分列与右侧单元格
            theory_avg_right_col = theory_avg_col + 1
            if theory_avg_right_col <= worksheet.max_column:
                right_cell_value = worksheet.cell(row=1, column=theory_avg_right_col).value
                if right_cell_value not in (None, ''):
                    print(f"警告: 右侧单元格原有值 '{right_cell_value}'，合并后将覆盖")
                worksheet.merge_cells(
                    start_row=1,
                    start_column=theory_avg_col,
                    end_row=1,
                    end_column=theory_avg_right_col
                )
                print(f"已合并专业理论平均分列: 第{theory_avg_col}列至第{theory_avg_right_col}列")
            else:
                print("未找到专业理论平均分右侧单元格，跳过合并")

            # 表格内容居中
            center_alignment = Alignment(horizontal='center', vertical='center')
            for row in worksheet.iter_rows(
                min_row=1,
                max_row=worksheet.max_row,
                min_col=1,
                max_col=worksheet.max_column
            ):
                for cell in row:
                    cell.alignment = center_alignment

            # 为填充过的列添加细黑色边框
            thin_side = Side(style='thin', color='000000')
            thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

            columns_to_border = list(range(start_col, course_end_col + 1))
            if theory_avg_col:
                columns_to_border.append(theory_avg_col)
            if ranking_col:
                columns_to_border.append(ranking_col)

            columns_to_border = sorted({col for col in columns_to_border if col and col <= worksheet.max_column})

            for col_idx in columns_to_border:
                for row_idx in range(1, worksheet.max_row + 1):
                    worksheet.cell(row=row_idx, column=col_idx).border = thin_border

        except Exception as e:
            print(f"填充模版失败: {e}")
            raise e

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
            
            # 处理填充逻辑...
            # 这里应该有实际的填充逻辑，暂时返回成功响应
            
             # ---------------------- v2.0 版本实现开始 ----------------------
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
                    flag = str(row['是否离校（必填）']).strip().lower() if pd.notna(row['是否离校（必填）']) else ''
                    if flag in ['否', 'no', '不', '不离校']:
                        stats_df.at[idx, '请输入离校时间（必填）'] = '不离校'
                        stats_df.at[idx, '请输入离校去向（必填）'] = '不离校'
                        stats_df.at[idx, '请输入返校时间（必填）'] = '不离校'

            # 如果使用信息文件，处理离校去向
            unmatched_students = []
            home_address_column = None
            if use_info_file and info_df is not None:
                for column in info_df.columns:
                    if '家庭地址' in column or '家庭住址' in column:
                        home_address_column = column
                        break
                if not home_address_column and len(info_df.columns) > 0:
                    home_address_column = info_df.columns[-1]

                if home_address_column:
                    for idx, row in stats_df.iterrows():
                        flag = str(row['是否离校（必填）']).strip().lower() if '是否离校（必填）' in stats_df.columns and pd.notna(row['是否离校（必填）']) else ''
                        if flag in ['否', 'no', '不', '不离校']:
                            continue
                        student_name = row.get('请输入你的姓名（必填）', '')
                        student_id = row.get('请输入你的学号（必填）', '')
                        destination = row.get('请输入离校去向（必填）', '')

                        student_info = None
                        if student_id and '学号' in info_df.columns:
                            student_info = info_df[info_df['学号'] == str(student_id)]
                        if (student_info is None or student_info.empty) and student_name and '姓名' in info_df.columns:
                            student_info = info_df[info_df['姓名'] == student_name]

                        if student_info is not None and not student_info.empty:
                            home_address = student_info.iloc[0].get(home_address_column, '')
                            if isinstance(destination, str) and destination.strip() in ['家', '回家']:
                                stats_df.at[idx, '请输入离校去向（必填）'] = home_address
                            else:
                                similarity = address_similarity(destination, home_address)
                                if similarity >= 0.2:
                                    stats_df.at[idx, '请输入离校去向（必填）'] = home_address
                                else:
                                    unmatched_students.append({'姓名': student_name, '学号': student_id, '离校去向': destination, '家庭地址': home_address, '相似度': similarity})
                        else:
                            if student_name or student_id:
                                unmatched_students.append({'姓名': student_name, '学号': student_id, '离校去向': destination, '家庭地址': '未找到', '相似度': 0})

            # 按学号排序
            if '请输入你的学号（必填）' in stats_df.columns:
                stats_df['请输入你的学号（必填）'] = stats_df['请输入你的学号（必填）'].astype(str)
                stats_df = stats_df.sort_values(by='请输入你的学号（必填）')

            # 写入模板表
            for index, row in stats_df.iterrows():
                current_row = start_row + stats_df.index.get_indexer([index])[0]
                template_ws.cell(row=current_row, column=1, value=stats_df.index.get_indexer([index])[0] + 1)
                col_index = 2
                for stats_col, template_col in column_mapping.items():
                    if stats_col in stats_df.columns:
                        template_ws.cell(row=current_row, column=col_index, value=row.get(stats_col, ''))
                    col_index += 1

            # 删除多余行
            last_row = start_row + len(stats_df) - 1
            for row_idx in range(template_ws.max_row, last_row, -1):
                template_ws.delete_rows(row_idx)

            # 保存到内存并转换 Base64
            output = io.BytesIO()
            template_wb.save(output)
            output.seek(0)
            import base64
            excel_base64 = base64.b64encode(output.getvalue()).decode('utf-8')

            response_data = {
                'unmatched_students': unmatched_students,
                'unmatched_count': len(unmatched_students),
                'excel_file': excel_base64,
                'filename': output_filename
            }

            return Response(response_data, status=status.HTTP_200_OK)
            # ---------------------- v2.0 版本实现结束 ----------------------
            
        except Exception as e:
            print(f"填充模板出错：{str(e)}")
            return Response({'error': f'处理文件失败：{str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
