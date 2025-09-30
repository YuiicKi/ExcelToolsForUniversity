# 安全说明 / Security Notes

## ⚠️ 重要提示

本项目当前使用开发配置，**不适合直接用于生产环境**。在部署到生产环境前，请务必进行以下安全加固。

## 开发环境配置

### Django Settings

当前 `compare_app/backend/compare_project/settings.py` 包含以下开发配置：

```python
SECRET_KEY = 'django-insecure-)6r2*z9vgvgmgy!_7!3=jqukt9nz7d2-vjnj!61d9w$5##r(g+'
DEBUG = True
ALLOWED_HOSTS = []
```

## 生产环境部署清单

### 1. 环境变量配置

创建 `.env` 文件（不要提交到 Git）：

```env
# Django 配置
SECRET_KEY=your-production-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-domain.com,www.your-domain.com

# 数据库配置（如果使用 PostgreSQL）
DATABASE_URL=postgresql://user:password@localhost:5432/dbname

# 其他敏感配置
EMAIL_HOST_PASSWORD=your-email-password
AWS_SECRET_ACCESS_KEY=your-aws-secret
```

### 2. 修改 Django Settings

修改 `settings.py` 使用环境变量：

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-fallback-key')
DEBUG = os.getenv('DEBUG', 'False') == 'True'
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')
```

安装依赖：

```bash
pip install python-dotenv
```

### 3. 数据库安全

- ✅ 开发环境：SQLite（已忽略 `db.sqlite3`）
- ⚠️ 生产环境：使用 PostgreSQL 或 MySQL
- ⚠️ 设置强密码
- ⚠️ 限制数据库访问权限
- ⚠️ 定期备份数据

### 4. 用户上传文件

- ✅ 已忽略 `compare_app/backend/media/excel_files/`（包含敏感学生数据）
- ⚠️ 生产环境建议：
  - 使用对象存储（AWS S3, 阿里云 OSS）
  - 设置文件大小限制
  - 实施文件类型验证
  - 添加病毒扫描

### 5. HTTPS 配置

生产环境必须使用 HTTPS：

```python
# settings.py
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

### 6. CORS 配置

当前允许所有来源（开发环境）：

```python
# settings.py - 开发环境
CORS_ALLOW_ALL_ORIGINS = True
```

生产环境应限制：

```python
# settings.py - 生产环境
CORS_ALLOWED_ORIGINS = [
    "https://your-domain.com",
    "https://www.your-domain.com",
]
```

### 7. 静态文件

生产环境配置：

```python
# settings.py
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_URL = '/static/'

# 使用 WhiteNoise 或 CDN
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # 添加这行
    # ...
]
```

### 8. 日志配置

配置生产环境日志：

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/error.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}
```

### 9. 依赖更新

定期更新依赖包：

```bash
pip list --outdated
pip install --upgrade package-name
```

### 10. 访问控制

- 添加用户认证（Django REST Framework 的 TokenAuthentication）
- 实施权限控制
- 添加 API 速率限制
- 记录审计日志

## 敏感数据保护

### 不应提交到 Git 的文件：

- ✅ `.env` - 环境变量
- ✅ `db.sqlite3` - 开发数据库
- ✅ `media/excel_files/*.xlsx` - 用户上传的 Excel 文件（包含学生成绩等敏感数据）
- ✅ `*.pyc` - Python 字节码
- ✅ `__pycache__/` - Python 缓存
- ✅ `.DS_Store` - macOS 系统文件
- ✅ `venv/` - Python 虚拟环境
- ✅ `node_modules/` - Node.js 依赖

### 已通过 .gitignore 保护的文件：

所有上述文件类型已在 `.gitignore` 中配置。

## 生产部署建议

### 推荐部署方案：

1. **Web 服务器**: Nginx + Gunicorn
2. **数据库**: PostgreSQL
3. **缓存**: Redis
4. **文件存储**: AWS S3 或阿里云 OSS
5. **容器化**: Docker + Docker Compose
6. **CI/CD**: GitHub Actions
7. **监控**: Sentry（错误追踪）+ Prometheus（性能监控）

### 最小化部署命令：

```bash
# 安装依赖
pip install -r compare_app/backend/requirements.txt
pip install gunicorn psycopg2-binary python-dotenv

# 收集静态文件
python manage.py collectstatic --noinput

# 运行数据库迁移
python manage.py migrate

# 使用 Gunicorn 启动
gunicorn --bind 0.0.0.0:8000 compare_project.wsgi:application
```

## 安全审计清单

上线前检查：

- [ ] SECRET_KEY 已更换为随机生成的密钥
- [ ] DEBUG = False
- [ ] ALLOWED_HOSTS 已配置正确的域名
- [ ] 数据库使用生产级数据库（PostgreSQL/MySQL）
- [ ] 启用 HTTPS
- [ ] 配置 CORS 白名单
- [ ] 添加用户认证
- [ ] 添加 API 速率限制
- [ ] 配置日志系统
- [ ] 设置防火墙规则
- [ ] 定期备份数据
- [ ] 配置错误监控（Sentry）
- [ ] 移除或保护调试端点
- [ ] 文件上传大小限制
- [ ] 输入验证和清理

## 报告安全问题

如发现安全漏洞，请通过以下方式报告：

- 创建 GitHub Issue（非紧急问题）
- 发送邮件至维护者（紧急问题）

**请勿公开披露安全漏洞，直到修复完成。**

## 许可证

本项目遵循 MIT 许可证。使用本项目即表示您同意自行承担安全风险。

---

**最后更新**: 2025-09-30