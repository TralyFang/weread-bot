#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WeRead Bot (微信读书阅读机器人) - 主入口文件

此文件是向后兼容的入口点，实际功能已迁移到 weread_bot 包中。
"""

# 导入主模块并运行
from weread_bot.app.main import main
import asyncio

if __name__ == "__main__":
    # 检查依赖
    missing_deps = []

    try:
        import yaml  # noqa: F401,F811
    except ImportError:
        missing_deps.append("PyYAML")

    try:
        from croniter import croniter  # noqa: F401,F811
    except ImportError:
        missing_deps.append("croniter")

    if missing_deps:
        print(f"❌ 缺少依赖: {', '.join(missing_deps)}")
        print("请安装: pip install -r requirements.txt")
        exit(1)

    # 运行程序
    asyncio.run(main())
