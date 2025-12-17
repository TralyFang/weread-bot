#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""日志配置模块"""

import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler

from weread_bot.core import LoggingConfig

def setup_logging(logging_config: LoggingConfig = None, verbose: bool = False):
    """设置日志"""
    if logging_config is None:
        logging_config = LoggingConfig()

    # 创建日志目录
    log_file_path = Path(logging_config.file)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    # 设置日志级别
    if verbose:
        log_level = logging.DEBUG
    else:
        level_map = {
            'DEBUG': logging.DEBUG,
            'INFO': logging.INFO,
            'WARNING': logging.WARNING,
            'ERROR': logging.ERROR,
            'CRITICAL': logging.CRITICAL
        }
        log_level = level_map.get(logging_config.level.upper(), logging.INFO)

    # 设置日志格式
    format_map = {
        'simple': '%(levelname)s - %(message)s',
        'detailed': '%(asctime)s - %(levelname)-8s - %(message)s',
        'json': ('{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
                 '"message": "%(message)s"}')
    }
    log_format = format_map.get(logging_config.format, format_map['detailed'])

    # 解析日志文件大小
    def parse_size(size_str: str) -> int:
        """解析大小字符串，如 '10MB' -> 10485760 bytes"""
        size_str = size_str.upper()
        if size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            return int(size_str)

    # 设置处理器
    handlers = []

    # 控制台处理器
    if logging_config.console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(console_handler)

    # 文件处理器（支持轮转）
    try:
        max_bytes = parse_size(logging_config.max_size)
        file_handler = RotatingFileHandler(
            logging_config.file,
            maxBytes=max_bytes,
            backupCount=logging_config.backup_count,
            encoding='utf-8'
        )
        file_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(file_handler)
    except Exception as e:
        # 如果轮转处理器失败，使用普通文件处理器
        file_handler = logging.FileHandler(
            logging_config.file, encoding='utf-8'
        )
        file_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(file_handler)
        print(f"警告: 日志轮转设置失败，使用普通文件处理器: {e}")

    # 配置根日志记录器
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers,
        force=True  # 强制重新配置
    )

