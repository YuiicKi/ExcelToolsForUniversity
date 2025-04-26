from rest_framework import serializers
from .models import ExcelFile, ComparisonResult

class ExcelFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExcelFile
        fields = ['id', 'file', 'name', 'uploaded_at']

class ComparisonResultSerializer(serializers.ModelSerializer):
    file1_name = serializers.ReadOnlyField(source='file1.name')
    file2_name = serializers.ReadOnlyField(source='file2.name')
    
    class Meta:
        model = ComparisonResult
        fields = ['id', 'file1', 'file2', 'file1_name', 'file2_name', 'column1', 'column2', 'result', 'created_at']
