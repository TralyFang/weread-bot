#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工具类和辅助函数模块"""

import random
import asyncio
import time
from typing import Tuple


class RandomHelper:
    """随机数助手类"""

    @staticmethod
    def parse_range(range_str: str) -> Tuple[float, float]:
        """解析范围字符串，如 "60-120" 或 "30" """
        if '-' in range_str:
            parts = range_str.split('-', 1)
            return float(parts[0]), float(parts[1])
        else:
            value = float(range_str)
            return value, value

    @staticmethod
    def get_random_from_range(range_str: str) -> float:
        """从范围字符串获取随机数"""
        min_val, max_val = RandomHelper.parse_range(range_str)
        return random.uniform(min_val, max_val)

    @staticmethod
    def get_random_int_from_range(range_str: str) -> int:
        """从范围字符串获取随机整数"""
        return int(RandomHelper.get_random_from_range(range_str))


class RateLimiter:
    """简单的异步速率限制器，按请求/分钟限制"""

    def __init__(self, rate_limit: int):
        self.rate_limit = max(0, rate_limit)
        self._interval = (60.0 / self.rate_limit) if self.rate_limit > 0 else 0
        self._lock = asyncio.Lock()
        self._last_acquire = 0.0

    async def acquire(self):
        """按需等待确保不超过速率"""
        if self.rate_limit <= 0:
            return

        async with self._lock:
            now = time.monotonic()
            wait_time = self._interval - (now - self._last_acquire)
            if wait_time > 0:
                await asyncio.sleep(wait_time)
                now = time.monotonic()
            self._last_acquire = now


class UserAgentRotator:
    """User-Agent轮换器"""

    USER_AGENTS = [
        ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
         '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'),
        ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
         '(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'),
        ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
         'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 '
         'Safari/537.36'),
        ('Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) '
         'Gecko/20100101 Firefox/132.0'),
        ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
         'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1.1 '
         'Safari/605.1.15')
    ]

    @classmethod
    def get_random_user_agent(cls) -> str:
        """获取随机User-Agent"""
        return random.choice(cls.USER_AGENTS)

