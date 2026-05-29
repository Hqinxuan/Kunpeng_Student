# 校园压力无感监测系统 - 项目规范

## 项目概述
Flask + SQLite Web 应用，通过 OpenCV 图像分析 + OCR 文字识别 + 关键词匹配，实现校园压力无感监测。

## 启动命令
```bash
python run.py              # 启动
python run.py --seed-demo  # 带演示数据启动
python seed_demo.py        # 仅生成演示数据
```

## 目录结构
- `app/routes/` - 路由（blueprint 模式）
- `app/services/` - 核心业务逻辑（图像分析、OCR、压力计算）
- `app/models.py` - 数据模型（8 张表）
- `app/templates/` - Jinja2 模板
- `static/` - CSS/JS
- `data/` - 种子数据（关键词库、干预措施）

## 关键约定
- 数据库：SQLite，自动创建于 `instance/campus_stress.db`
- 上传文件：存储于 `uploads/YYYY-MM/`
- API：`/api/*` 返回 JSON，其余返回 HTML
- 认证：Flask-Login session，所有页面需登录
- 管理员：默认 admin / admin123

## 验证方式
1. 启动后打开 http://127.0.0.1:5000
2. admin / admin123 登录
3. 仪表盘应展示数据，每个页面正常加载
4. 监控 API：`curl -b cookies.txt http://127.0.0.1:5000/api/dashboard/summary`
