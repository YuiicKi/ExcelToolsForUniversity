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
import traceback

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
        使用xlwings将课程成绩填充到模板表，完整保留表头结构

        步骤：
        1. 读取成绩表，获取所有课程（排除公共选修和空值）
        2. 使用xlwings在模版表的姓名列后插入n-1列（因为已有1列空列）
        3. 按顺序填充课程名称到空列中
        4. 填充对应学分
        5. 根据课程名称创建查询映射，填充每个学生每门课的折算成绩
        """
        import xlwings as xw
        import shutil
        import tempfile
        import traceback
        import os
        import time

        try:
            # 初始化xlwings引擎（跨平台兼容）
            if xw.engines.active is None:
                import platform
                if platform.system() == 'Darwin':  # macOS
                    import xlwings._xlmac as xlmac
                    xw.engines.active = xlmac.Engine()
                elif platform.system() == 'Windows':
                    import xlwings._xlwindows as xlwindows
                    xw.engines.active = xlwindows.Engine()
            template_file = request.FILES.get('template_file')
            score_file = request.FILES.get('score_file')
            fitness_file = request.FILES.get('fitness_file')  # 体测成绩表
            custom_filename = request.data.get('custom_filename', '')
            visible_mode = request.data.get('visible_mode', 'false').lower() == 'true'  # 可视化模式

            # 获取用户选择的课程列表
            selected_courses_json = request.data.get('selected_courses', '[]')
            try:
                selected_courses = json.loads(selected_courses_json)
            except:
                selected_courses = []

            if not template_file or not score_file:
                return Response({'error': '缺少文件参数'}, status=status.HTTP_400_BAD_REQUEST)

            if not selected_courses:
                return Response({'error': '请至少选择一门课程'}, status=status.HTTP_400_BAD_REQUEST)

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
                print(f"体测成绩表路径: {fitness_path}")

            print(f"\n{'='*80}")
            print(f"步骤1：读取成绩表，获取所有课程（排除公共选修）")
            print(f"{'='*80}")

            # 读取成绩表，查找表头行
            df_header = pd.read_excel(score_path, nrows=5, header=None)
            header_row = 0
            for i in range(5):
                try:
                    test_df = pd.read_excel(score_path, header=i)
                    if '课程名称' in test_df.columns and '课程性质' in test_df.columns:
                        header_row = i
                        break
                except:
                    continue

            df = pd.read_excel(score_path, header=header_row)
            print(f"成绩表: {df.shape[0]}行, {df.shape[1]}列")

            # 查找关键列
            course_name_col = None
            course_type_col = None
            credit_col = None
            student_id_col = df.columns[0]
            score_col = None

            for col in df.columns:
                col_str = str(col).strip()
                if '课程名称' in col_str:
                    course_name_col = col
                elif '课程性质' in col_str:
                    course_type_col = col
                elif '学分' in col_str:
                    credit_col = col
                elif '折算成绩' in col_str:
                    score_col = col
                elif '总评成绩' in col_str and score_col is None:
                    score_col = col

            if not course_name_col or not course_type_col or not score_col:
                return Response({'error': f'成绩表缺少必要列。可用列: {list(df.columns)}'}, status=status.HTTP_400_BAD_REQUEST)

            print(f"关键列: 课程名称={course_name_col}, 课程性质={course_type_col}, 学分={credit_col}, 成绩={score_col}")

            # 筛选课程：排除公共选修和空值
            course_type_values = df[course_type_col].astype(str).str.strip()
            filtered_df = df[
                (course_type_values != '公共选修') &
                (~course_type_values.isin(['', 'nan', 'None', 'NaN']))
            ]
            print(f"筛选后: {len(filtered_df)}行")

            # 从所有课程中筛选出用户选择的课程及其学分
            course_credit_map = {}  # {课程名: 学分}

            for _, row in filtered_df.iterrows():
                course_name = str(row[course_name_col]).strip() if pd.notna(row[course_name_col]) else None
                if not course_name:
                    continue

                # 跳过体育课程
                if course_name.startswith('体育'):
                    continue

                # 统一英语和日语为外语
                original_name = course_name
                if '英语' in course_name or course_name.startswith('日语'):
                    course_name = '外语'

                # 只处理用户选择的课程
                if course_name not in selected_courses:
                    continue

                # 获取学分
                credit = None
                if credit_col and pd.notna(row[credit_col]):
                    try:
                        credit = float(row[credit_col])
                    except:
                        pass

                # 记录课程和学分（第一次出现的课程）
                if course_name not in course_credit_map:
                    course_credit_map[course_name] = credit

            # 按用户选择的顺序构建课程列表
            course_list = [(course, course_credit_map.get(course, 0)) for course in selected_courses if course in course_credit_map]

            print(f"用户选择了{len(selected_courses)}门课程")
            print(f"成绩表中找到{len(course_list)}门课程")
            for course, credit in course_list[:10]:
                print(f"  - {course}: {credit}学分")
            if len(course_list) > 10:
                print(f"  ... 还有{len(course_list) - 10}门课程")

            # 构建学生成绩映射: {学号: {课程名: 成绩}}
            student_scores_map = {}

            for _, row in filtered_df.iterrows():
                student_id_raw = row[student_id_col]
                if pd.isna(student_id_raw):
                    continue

                # 统一学号格式
                if isinstance(student_id_raw, (int, float)):
                    student_id = str(int(student_id_raw))
                else:
                    student_id = str(student_id_raw).strip()
                    if '.' in student_id and student_id.replace('.', '').isdigit():
                        student_id = str(int(float(student_id)))

                course_name = str(row[course_name_col]).strip() if pd.notna(row[course_name_col]) else None
                if not course_name or course_name.startswith('体育'):
                    continue

                # 统一英语和日语为外语
                if '英语' in course_name or course_name.startswith('日语'):
                    course_name = '外语'

                # 只记录用户选择的课程的成绩
                if course_name not in selected_courses:
                    continue

                score = row[score_col] if pd.notna(row[score_col]) else None

                if student_id and score is not None:
                    if student_id not in student_scores_map:
                        student_scores_map[student_id] = {}
                    student_scores_map[student_id][course_name] = score

            print(f"共{len(student_scores_map)}个学生有成绩数据")
            sample_students = list(student_scores_map.items())[:3]
            for sid, courses in sample_students:
                print(f"  学生{sid}: {len(courses)}门课程")

            print(f"\n{'='*80}")
            print(f"步骤2：使用xlwings打开模版并插入列")
            print(f"{'='*80}")

            # 创建临时工作文件
            temp_dir = tempfile.mkdtemp()
            temp_template = os.path.join(temp_dir, 'template_work.xlsx')
            shutil.copy(template_path, temp_template)

            # 打开Excel并优化性能
            app = xw.App(visible=visible_mode)  # 根据用户选择决定是否显示
            if not visible_mode:
                app.screen_updating = False  # 关闭屏幕更新
                app.calculation = 'manual'  # 关闭自动计算
            wb = app.books.open(temp_template)
            ws = wb.sheets[0]

            if visible_mode:
                print("【可视化模式】Excel窗口已打开，可以实时查看填充过程")

            # 姓名在C列，D列有1个空列，需要插入n-1列
            # 从E列开始插入
            cols_to_insert = len(course_list) - 1

            if cols_to_insert > 0:
                print(f"需要插入{cols_to_insert}列（从E列开始）")
                # 计算结束列：E列索引5，插入cols_to_insert列，范围是E到E+cols_to_insert-1
                start_col_idx = 5  # E列
                end_col_idx = start_col_idx + cols_to_insert - 1

                start_col = get_column_letter(start_col_idx)
                end_col = get_column_letter(end_col_idx)

                print(f"插入范围: {start_col}:{end_col}")
                ws.range(f'{start_col}:{end_col}').insert(shift='right')
                print("插入完成")

            print(f"\n{'='*80}")
            print(f"步骤3：批量填充课程名称和学分")
            print(f"{'='*80}")

            # 批量填充课程名称（第5行）
            course_names = [course_name for course_name, _ in course_list]
            ws.range((5, 4), (5, 4 + len(course_list) - 1)).value = course_names
            print(f"已填充{len(course_names)}个课程名称")

            # 批量填充学分（第6行）
            credits = [credit if credit else 0 for _, credit in course_list]
            ws.range((6, 4), (6, 4 + len(course_list) - 1)).value = credits
            print(f"已填充{len(credits)}个学分")

            print(f"\n{'='*80}")
            print(f"步骤4：批量填充学生成绩")
            print(f"{'='*80}")

            # 先读取所有学号，准备批量数据
            student_rows = []
            row = 7
            while row <= 200:
                student_id_raw = ws.range((row, 2)).value
                if not student_id_raw:
                    row += 1
                    if row > 50 and len(student_rows) == 0:
                        break
                    continue

                # 统一学号格式
                if isinstance(student_id_raw, (int, float)):
                    student_id = str(int(student_id_raw))
                else:
                    student_id = str(student_id_raw).strip()
                    if '.' in student_id and student_id.replace('.', '').isdigit():
                        student_id = str(int(float(student_id)))

                if student_id in student_scores_map:
                    student_rows.append((row, student_id))

                row += 1

            print(f"找到{len(student_rows)}个学生需要填充成绩")

            # 批量填充成绩数据
            filled_count = 0
            for row, student_id in student_rows:
                student_courses = student_scores_map[student_id]
                # 构建该学生这一行的成绩数据
                scores = [student_courses.get(course_name, '') for course_name, _ in course_list]
                # 批量写入这一行
                ws.range((row, 4), (row, 4 + len(course_list) - 1)).value = scores
                filled_count += len([s for s in scores if s != ''])

            print(f"共填充{filled_count}个成绩数据")

            print(f"\n{'='*80}")
            print(f"步骤6：处理体育成绩、专业理论平均分、排名")
            print(f"{'='*80}")

            # 原本体育成绩在G列（第7列），插入n-1列后，位置是7+n-1
            # 专业理论平均分在体育成绩左侧2列
            # 课程范围：D列到D+n-1列（第4列到第4+n-1列）
            num_courses = len(course_list)
            first_course_col = 4  # D列
            last_course_col = 4 + num_courses - 1  # 最后一门课程的列

            # 专业理论平均分列 = 最后一门课程列 + 1
            avg_col = last_course_col + 1
            # 排名列 = 专业理论平均分列 + 1
            rank_col = avg_col + 1
            # 体育成绩列 = 排名列 + 1
            sports_col = rank_col + 1
            # 体测成绩列 = 体育成绩列 + 1
            fitness_col = sports_col + 1

            print(f"课程范围: 第{first_course_col}列到第{last_course_col}列")
            print(f"专业理论平均分: 第{avg_col}列")
            print(f"排名: 第{rank_col}列")
            print(f"体育成绩: 第{sports_col}列")
            print(f"体测成绩: 第{fitness_col}列")

            # 提取体育成绩（从成绩表中）
            sports_scores_map = {}  # {学号: 体育成绩}

            for _, row in filtered_df.iterrows():
                student_id_raw = row[student_id_col]
                if pd.isna(student_id_raw):
                    continue

                # 统一学号格式
                if isinstance(student_id_raw, (int, float)):
                    student_id = str(int(student_id_raw))
                else:
                    student_id = str(student_id_raw).strip()
                    if '.' in student_id and student_id.replace('.', '').isdigit():
                        student_id = str(int(float(student_id)))

                course_name = str(row[course_name_col]).strip() if pd.notna(row[course_name_col]) else None
                if not course_name or not course_name.startswith('体育'):
                    continue

                score = row[score_col] if pd.notna(row[score_col]) else None
                if student_id and score is not None:
                    # 如果有多个体育成绩，取最高分
                    if student_id not in sports_scores_map or score > sports_scores_map[student_id]:
                        sports_scores_map[student_id] = score

            print(f"找到{len(sports_scores_map)}个学生的体育成绩")

            # 读取体测成绩表
            fitness_scores_map = {}  # {学号: 体测总分}
            if fitness_path:
                print("\n读取体测成绩表...")
                fitness_df = pd.read_excel(fitness_path)
                print(f"体测表: {fitness_df.shape[0]}行")

                # 第1列是学号，第15列（索引14）是总分2
                fitness_student_col = fitness_df.columns[0]
                fitness_score_col = '总分2'

                for _, row_data in fitness_df.iterrows():
                    student_id_raw = row_data[fitness_student_col]
                    if pd.isna(student_id_raw):
                        continue

                    # 统一学号格式
                    if isinstance(student_id_raw, (int, float)):
                        student_id = str(int(student_id_raw))
                    else:
                        student_id = str(student_id_raw).strip()
                        if '.' in student_id and student_id.replace('.', '').isdigit():
                            student_id = str(int(float(student_id)))

                    fitness_score = row_data[fitness_score_col] if pd.notna(row_data[fitness_score_col]) else None
                    if student_id and fitness_score is not None:
                        fitness_scores_map[student_id] = fitness_score

                print(f"找到{len(fitness_scores_map)}个学生的体测成绩")

            # 填充专业理论平均分公式、排名公式、体育成绩、体测成绩
            row = 7
            sports_filled = 0
            fitness_filled = 0
            formula_filled = 0

            while row <= 200:
                student_id_raw = ws.range((row, 2)).value  # B列
                if not student_id_raw:
                    row += 1
                    if row > 50 and formula_filled == 0:
                        break
                    continue

                # 统一学号格式
                if isinstance(student_id_raw, (int, float)):
                    student_id = str(int(student_id_raw))
                else:
                    student_id = str(student_id_raw).strip()
                    if '.' in student_id and student_id.replace('.', '').isdigit():
                        student_id = str(int(float(student_id)))

                # 填充专业理论平均分公式
                # =SUMPRODUCT(D7:R7*$D$6:$R$6*(D7:R7<>""))/SUMPRODUCT($D$6:$R$6*(D7:R7<>""))
                avg_formula = f'=SUMPRODUCT({ws.range((row, first_course_col)).get_address(False, False)}:{ws.range((row, last_course_col)).get_address(False, False)}*{ws.range((6, first_course_col)).get_address(True, True)}:{ws.range((6, last_course_col)).get_address(True, True)}*({ws.range((row, first_course_col)).get_address(False, False)}:{ws.range((row, last_course_col)).get_address(False, False)}<>""))/SUMPRODUCT({ws.range((6, first_course_col)).get_address(True, True)}:{ws.range((6, last_course_col)).get_address(True, True)}*({ws.range((row, first_course_col)).get_address(False, False)}:{ws.range((row, last_course_col)).get_address(False, False)}<>""))'
                ws.range((row, avg_col)).value = avg_formula

                formula_filled += 1
                if formula_filled <= 3:
                    print(f"第{row}行专业理论平均分公式: {avg_formula[:50]}...")

                # 填充体育成绩
                if student_id in sports_scores_map:
                    ws.range((row, sports_col)).value = sports_scores_map[student_id]
                    sports_filled += 1

                # 填充体测成绩
                if student_id in fitness_scores_map:
                    ws.range((row, fitness_col)).value = fitness_scores_map[student_id]
                    fitness_filled += 1

                row += 1

            print(f"填充了{formula_filled}个平均分公式")
            print(f"填充了{sports_filled}个体育成绩")
            print(f"填充了{fitness_filled}个体测成绩")

            # 填充排名公式（需要等所有平均分计算完）
            print("\n填充排名公式...")
            row = 7
            rank_filled = 0
            first_student_row = 7
            last_student_row = 6 + formula_filled  # 最后一个学生行

            row = first_student_row
            while row <= last_student_row:
                # RANK公式: =RANK(当前行平均分, 所有平均分范围, 0)
                rank_formula = f'=RANK({ws.range((row, avg_col)).get_address(False, False)},{ws.range((first_student_row, avg_col)).get_address(True, True)}:{ws.range((last_student_row, avg_col)).get_address(True, True)},0)'
                ws.range((row, rank_col)).value = rank_formula
                rank_filled += 1

                if rank_filled <= 3:
                    print(f"第{row}行排名公式: {rank_formula[:50]}...")

                row += 1

            print(f"填充了{rank_filled}个排名公式")

            # 保存并关闭
            print("\n保存文件...")
            if not visible_mode:
                app.calculation = 'automatic'  # 恢复自动计算，让公式生效
            wb.save()

            if visible_mode:
                print("【可视化模式】文件已保存，请手动关闭Excel窗口")
                # 可视化模式下不自动关闭，让用户查看
                time.sleep(2)  # 等待2秒让用户看到

            wb.close()
            app.quit()

            # 读取保存后的文件转换为base64
            import base64
            with open(temp_template, 'rb') as f:
                excel_base64 = base64.b64encode(f.read()).decode('utf-8')

            # 清理临时文件（Windows上可能需要重试）
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    shutil.rmtree(temp_dir)
                    break
                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"清理临时文件失败（尝试 {attempt + 1}/{max_retries}），等待重试...")
                        time.sleep(0.5)
                    else:
                        print(f"警告：无法清理临时文件 {temp_dir}: {str(e)}")

            # 确定文件名
            if custom_filename and custom_filename.strip():
                final_filename = custom_filename.strip()
                if not final_filename.endswith('.xlsx'):
                    final_filename += '.xlsx'
            else:
                final_filename = f'填充课程和成绩_{template_file.name}'

            print(f"\n{'='*80}")
            print(f"完成！文件名: {final_filename}")
            print(f"课程数: {len(course_list)}, 成绩数: {filled_count}")
            print(f"{'='*80}\n")

            return Response({
                'excel_file': excel_base64,
                'filename': final_filename,
                'course_count': len(course_list),
                'filled_scores_count': filled_count,
                'message': f'成功填充了{len(course_list)}门课程和{filled_count}个成绩数据'
            })

        except Exception as e:
            print(f"填充课程出错：{str(e)}")
            traceback.print_exc()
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
