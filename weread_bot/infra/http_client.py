#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP客户端模块"""

import time
import asyncio
import httpx
from typing import Dict, Any, Tuple, List

from weread_bot.core import NetworkConfig
from weread_bot.infra import RateLimiter, RandomHelper


class HttpClient:
    """异步HTTP客户端封装，内置重试与速率限制"""

    def __init__(self, config: NetworkConfig):
        self.config = config
        self.request_times: List[float] = []
        self._rate_limiter = RateLimiter(config.rate_limit)
        self._client = httpx.AsyncClient(
            timeout=config.timeout,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=20)
        )

    async def close(self):
        await self._client.aclose()

    async def post_json(
        self, url: str, data: dict, headers: dict, cookies: dict
    ) -> Tuple[dict, float]:
        response, elapsed = await self._request_with_retries(
            url, headers=headers, cookies=cookies, json_data=data
        )
        return response.json(), elapsed

    async def post_raw(
        self, url: str, headers: dict = None, cookies: dict = None,
        json_data: dict = None, data: Any = None
    ) -> Tuple[httpx.Response, float]:
        return await self._request_with_retries(
            url, headers=headers, cookies=cookies,
            json_data=json_data, data=data
        )

    async def _request_with_retries(
        self, url: str, headers: dict = None, cookies: dict = None,
        json_data: dict = None, data: Any = None
    ) -> Tuple[httpx.Response, float]:
        attempts = max(1, self.config.retry_times)
        last_error = None

        for attempt in range(attempts):
            start_time = time.time()
            try:
                await self._rate_limiter.acquire()
                response = await self._client.post(
                    url,
                    headers=headers,
                    cookies=cookies,
                    json=json_data,
                    data=data
                )
                response.raise_for_status()
                elapsed = time.time() - start_time
                self.request_times.append(elapsed)
                return response, elapsed
            except Exception as exc:
                elapsed = time.time() - start_time
                self.request_times.append(elapsed)
                last_error = exc
                if attempt < attempts - 1:
                    delay = RandomHelper.get_random_from_range(
                        self.config.retry_delay
                    )
                    await asyncio.sleep(delay)
                else:
                    break

        raise last_error if last_error else RuntimeError("请求失败")

    def get_average_response_time(self) -> float:
        """获取平均响应时间"""
        if self.request_times:
            return sum(self.request_times) / len(self.request_times)
        return 0.0

