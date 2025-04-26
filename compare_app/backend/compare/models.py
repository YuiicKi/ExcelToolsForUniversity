from django.db import models

# Create your models here.
class ExcelFile(models.Model):
    file = models.FileField(upload_to='excel_files/')
    name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class ComparisonResult(models.Model):
    file1 = models.ForeignKey(ExcelFile, on_delete=models.CASCADE, related_name='comparisons_as_file1')
    file2 = models.ForeignKey(ExcelFile, on_delete=models.CASCADE, related_name='comparisons_as_file2')
    column1 = models.CharField(max_length=10)  # 例如 'B'
    column2 = models.CharField(max_length=10)  # 例如 'E'
    result = models.JSONField(null=True, blank=True)  # 存储比较结果
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'比较 {self.file1.name} 和 {self.file2.name}'
