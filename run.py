"""
校园压力无感监测系统 - 入口
Campus Stress Monitoring System

用法:
    python run.py              # 启动系统
    python run.py --seed-demo  # 生成演示数据并启动
    python seed_demo.py        # 仅生成演示数据
"""

import sys
import os

if '--seed-demo' in sys.argv:
    from seed_demo import seed_demo
    print("正在生成演示数据...")
    seed_demo()

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
