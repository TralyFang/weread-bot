#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""主入口模块"""

import asyncio
import argparse
import logging
from pathlib import Path

from weread_bot.config import ConfigManager
from weread_bot.app import WeReadApplication
from weread_bot.infra import CurlParser, setup_logging
from weread_bot.features import NotificationService
from weread_bot.core import WeReadConfig


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="微信读书智能阅读机器人",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
启动模式说明:
  immediate  - 立即执行一次阅读会话后退出（默认）
  scheduled  - 根据cron表达式定时执行
  daemon     - 守护进程模式，持续运行并定期执行会话

示例:
  python weread-bot.py                    # 立即执行
  python weread-bot.py --mode scheduled   # 定时执行
  python weread-bot.py --mode daemon      # 守护进程模式
        """
    )

    parser.add_argument(
        "--mode", "-m",
        choices=["immediate", "scheduled", "daemon"],
        help="启动模式"
    )

    parser.add_argument(
        "--config", "-c",
        default="config.yaml",
        help="配置文件路径 (默认: config.yaml)"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="启用详细日志输出"
    )

    return parser.parse_args()


async def _validate_curl_configs(config: WeReadConfig):
    """
    验证所有CURL配置的合法性

    Args:
        config: 微信读书配置对象

    Raises:
        ValueError: 当CURL配置验证失败时
    """
    # 如果配置了多用户，验证每个用户的配置
    if config.users:
        logging.info(f"🔍 验证多用户CURL配置，共 {len(config.users)} 个用户")

        for user_config in config.users:
            curl_content = ""

            # 获取用户的CURL配置
            if user_config.file_path and Path(user_config.file_path).exists():
                try:
                    with open(user_config.file_path, 'r', encoding='utf-8') as f:
                        curl_content = f.read().strip()
                except Exception as e:
                    logging.error(f"❌ 用户 {user_config.name} CURL文件读取失败: {e}")
                    raise ValueError(f"用户 {user_config.name} 的CURL配置文件无法读取: {e}")

            elif user_config.content:
                curl_content = user_config.content

            if not curl_content:
                logging.error(f"❌ 用户 {user_config.name} 未配置CURL数据，请检查配置文件")
                raise ValueError(f"用户 {user_config.name} 未配置CURL数据，请检查配置文件")

            # 解析和验证
            try:
                headers, cookies, curl_data = CurlParser.parse_curl_command(curl_content)
                is_valid, validation_errors = CurlParser.validate_curl_headers(
                    headers, cookies, curl_data, user_config.name
                )

                if not is_valid:
                    error_msg = (
                        f"❌ 用户 {user_config.name} CURL配置验证失败:\n"
                        + "\n".join(f"  • {error}" for error in validation_errors)
                    )
                    logging.error(error_msg)
                    raise ValueError(error_msg)

            except Exception as e:
                error_msg = f"❌ 用户 {user_config.name} CURL配置解析失败: {e}"
                logging.error(error_msg)
                raise ValueError(error_msg)
    else:
        # 单用户模式验证
        curl_content = ""

        if config.curl_file_path and Path(config.curl_file_path).exists():
            try:
                with open(config.curl_file_path, 'r', encoding='utf-8') as f:
                    curl_content = f.read().strip()
            except Exception as e:
                logging.error(f"❌ 全局CURL文件读取失败: {e}")
                raise ValueError(f"全局CURL配置文件无法读取: {e}")

        elif config.curl_content:
            curl_content = config.curl_content

        # 如果没有CURL配置，则退出
        if not curl_content:
            logging.error("❌ 未配置CURL数据，请检查配置文件")
            raise ValueError("未配置CURL数据，请检查配置文件")

        # 解析和验证
        try:
            headers, cookies, curl_data = CurlParser.parse_curl_command(curl_content)
            is_valid, validation_errors = CurlParser.validate_curl_headers(
                headers, cookies, curl_data, "default"
            )

            if not is_valid:
                error_msg = (
                    "❌ 全局CURL配置验证失败:\n"
                    + "\n".join(f"  • {error}" for error in validation_errors)
                )
                logging.error(error_msg)
                raise ValueError(error_msg)

        except Exception as e:
            error_msg = f"❌ 全局CURL配置解析失败: {e}"
            logging.error(error_msg)
            raise ValueError(error_msg)

    logging.info("✅ 所有CURL配置验证通过")


async def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()

    try:
        # 加载配置
        config_manager = ConfigManager(args.config)
        config = config_manager.config

        # 使用配置设置日志
        setup_logging(config.logging, verbose=args.verbose)

        # 命令行参数覆盖配置文件
        if args.mode:
            config.startup_mode = args.mode
            logging.info(f"🔧 命令行参数覆盖启动模式: {args.mode}")

        # 验证CURL配置（早期验证）
        await _validate_curl_configs(config)

        # 打印启动信息
        logging.info("\n" + config.get_startup_info())

        # 创建并运行应用程序
        app = WeReadApplication(config)
        await app.run()

    except KeyboardInterrupt:
        logging.info("👋 用户中断，程序退出")
    except Exception as e:
        error_msg = f"❌ 程序运行错误: {e}"
        logging.error(error_msg)

        # 尝试发送错误通知
        try:
            config_manager = ConfigManager(
                args.config if 'args' in locals() else "config.yaml"
            )
            notification_service = NotificationService(
                config_manager.config.notification
            )
            await notification_service.send_notification_async(error_msg)
        except Exception:
            pass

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

