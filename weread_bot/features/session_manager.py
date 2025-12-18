#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""会话管理模块"""

import time
import random
import hashlib
import logging
import urllib.parse
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, Tuple
from pathlib import Path

from weread_bot.core import (
    WeReadConfig, UserConfig, ReadingConfig, ReadingSession
)
from weread_bot.infra import HttpClient, CurlParser, RandomHelper, UserAgentRotator
from weread_bot.features import (
    NotificationService, SmartReadingManager, HumanBehaviorSimulator
)

class WeReadSessionManager:
    """微信读书会话管理器"""

    # 微信读书API常量
    KEY = "3c5c8717f3daf09iop3423zafeqoi"
    READ_URL = "https://weread.qq.com/web/book/read"
    RENEW_URL = "https://weread.qq.com/web/login/renewal"
    FIX_SYNCKEY_URL = "https://weread.qq.com/web/book/chapterInfos"

    # 默认请求数据
    DEFAULT_DATA = {
        "appId": "app_id",  # 应用的唯一标识符
        "b": "book_id",  # 书籍或章节的唯一标识符
        "c": "chapter_id",  # 内容的唯一标识符，可能是页面或具体段落
        "ci": "chapter_index",  # 章节或部分的索引
        "co": "page_number",  # 内容的具体位置或页码
        "sm": "content",  # 当前阅读的内容描述或摘要
        "pr": "page_number",  # 页码或段落索引
        "rt": "reading_time",  # 阅读时长或阅读进度
        "ts": time.time() * 1000,  # 时间戳，毫秒级
        "rn": "random_number",  # 随机数或请求编号
        "sg": "sha256_hash",  # 安全签名
        "ct": time.time(),  # 时间戳，秒级
        "ps": "user_id",  # 用户标识符或会话标识符
        "pc": "device_id",  # 设备标识符或客户端标识符
        "s": "36cc0815"  # 校验和或哈希值
    }

    def __init__(self, config: WeReadConfig, user_config: UserConfig = None):
        self.config = config
        self.user_config = user_config
        self.user_name = user_config.name if user_config else "default"

        # 应用用户特定的阅读配置覆盖
        self.effective_reading_config = self._apply_reading_overrides(
            config.reading, user_config
        )

        self.http_client = HttpClient(config.network)
        self.notification_service = NotificationService(config.notification)
        self.behavior_simulator = HumanBehaviorSimulator(
            config.human_simulation
        )
        self.reading_manager = SmartReadingManager(
            self.effective_reading_config
        )
        self.session_stats = ReadingSession(user_name=self.user_name)

        # 动态创建cookie数据，使用配置中的ql值
        self.cookie_data = {"rq": "%2Fweb%2Fbook%2Fread", "ql": config.hack.cookie_refresh_ql}

        self.headers = {}
        self.cookies = {}
        self.data = self.DEFAULT_DATA.copy()
        self.session_user_agent = None  # 会话级别的User-Agent

        self._load_curl_config()
        self._initialize_session_user_agent()

    def _apply_reading_overrides(
        self, base_config: ReadingConfig, user_config: UserConfig
    ) -> ReadingConfig:
        """应用用户特定的阅读配置覆盖"""
        if not user_config or not user_config.reading_overrides:
            return base_config

        # 创建基础配置的副本
        from dataclasses import replace
        effective_config = replace(base_config)

        # 应用覆盖配置
        overrides = user_config.reading_overrides
        if "mode" in overrides:
            effective_config.mode = overrides["mode"]
        if "target_duration" in overrides:
            effective_config.target_duration = overrides["target_duration"]
        if "reading_interval" in overrides:
            effective_config.reading_interval = overrides["reading_interval"]
        if "use_curl_data_first" in overrides:
            effective_config.use_curl_data_first = overrides[
                "use_curl_data_first"
            ]
        if "fallback_to_config" in overrides:
            effective_config.fallback_to_config = overrides[
                "fallback_to_config"
            ]

        logging.info(
            f"📋 用户 {user_config.name} 应用配置覆盖: "
            f"模式={effective_config.mode}, "
            f"时长={effective_config.target_duration}, "
            f"间隔={effective_config.reading_interval}"
        )

        return effective_config

    def _load_curl_config(self):
        """加载CURL配置"""
        curl_content = ""

        # 如果是多用户模式，优先使用用户特定的配置
        if self.user_config:
            # 用户特定的文件路径
            if (self.user_config.file_path and
                    Path(self.user_config.file_path).exists()):
                try:
                    with open(
                        self.user_config.file_path, 'r', encoding='utf-8'
                    ) as f:
                        curl_content = f.read().strip()
                    logging.info(
                        f"✅ 用户 {self.user_name} 已从文件加载CURL配置: "
                        f"{self.user_config.file_path}"
                    )
                except Exception as e:
                    logging.error(
                        f"❌ 用户 {self.user_name} CURL配置文件读取失败: {e}"
                    )

            # 用户特定的内容
            elif self.user_config.content:
                curl_content = self.user_config.content
                logging.info(f"✅ 用户 {self.user_name} 已从配置加载CURL内容")

        # 回退到全局配置
        if not curl_content:
            # 优先从文件读取
            if (self.config.curl_file_path and
                    Path(self.config.curl_file_path).exists()):
                try:
                    with open(
                        self.config.curl_file_path, 'r', encoding='utf-8'
                    ) as f:
                        curl_content = f.read().strip()
                    logging.info(
                        f"✅ 已从全局文件加载CURL配置: "
                        f"{self.config.curl_file_path}"
                    )
                except Exception as e:
                    logging.error(f"❌ 全局CURL配置文件读取失败: {e}")

            # 其次从环境变量读取
            elif self.config.curl_content:
                curl_content = self.config.curl_content
                logging.info("✅ 已从环境变量加载CURL配置")

        # 解析CURL配置
        if curl_content:
            try:
                self.headers, self.cookies, curl_data = (
                    CurlParser.parse_curl_command(curl_content)
                )

                # 验证CURL配置的合法性
                is_valid, validation_errors = CurlParser.validate_curl_headers(
                    self.headers, self.cookies, curl_data, self.user_name
                )

                if not is_valid:
                    error_msg = (
                        f"❌ 用户 {self.user_name} CURL 配置验证失败:\n"
                        + "\n".join(f"  • {error}" for error in validation_errors)
                        + f"\n请检查您的CURL配置是否正确，并确保包含所有必需的认证信息。"
                    )
                    logging.error(error_msg)
                    raise ValueError(error_msg)

                # 如果从CURL中提取到请求数据，则使用它替换默认数据
                if curl_data:
                    # 验证必需字段
                    required_fields = ['appId', 'b', 'c']
                    missing_fields = [
                        field for field in required_fields
                        if field not in curl_data
                    ]

                    if not missing_fields:
                        # 使用提取的数据，但保留时间戳相关字段的动态生成
                        self.data.update(curl_data)
                        
                        # 确保用户身份标识符的完整性和正确性
                        self._validate_and_log_user_identity()

                        logging.info(
                            f"✅ 用户 {self.user_name} 已使用CURL中的请求数据，"
                            f"包含字段: {list(curl_data.keys())}"
                        )

                        # 设置智能阅读管理器的CURL数据起点
                        if 'b' in curl_data and 'c' in curl_data:
                            # 传递CURL中的ci值给阅读管理器
                            curl_ci = curl_data.get('ci')
                            self.reading_manager.set_curl_data(
                                curl_data['b'], curl_data['c']
                            )
                            # 如果阅读管理器没有设置章节索引，则使用CURL中的值
                            if (self.reading_manager.current_chapter_ci is None
                                    and curl_ci is not None):
                                self.reading_manager.current_chapter_ci = curl_ci
                                logging.info(
                                    f"📋 使用CURL中的章节索引: ci={curl_ci}"
                                )
                    else:
                        logging.warning(
                            f"⚠️ 用户 {self.user_name} CURL数据缺少必需字段: "
                            f"{missing_fields}，使用默认数据"
                        )
                        # 初始化阅读管理器使用配置数据
                        self.reading_manager.set_curl_data("", "")
                else:
                    logging.info(
                        f"ℹ️ 用户 {self.user_name} CURL命令中未找到请求数据，"
                        f"使用默认数据"
                    )
                    self.reading_manager.set_curl_data("", "")

                logging.info(f"✅ 用户 {self.user_name} CURL配置解析成功")
            except Exception as e:
                logging.error(f"❌ 用户 {self.user_name} CURL配置解析失败: {e}")
                raise
        else:
            error_msg = f"❌ 用户 {self.user_name} 未找到有效的CURL配置"
            logging.error(error_msg)
            raise ValueError(
                f"用户 {self.user_name} 未找到有效的CURL配置，"
                f"请检查 WEREAD_CURL_BASH_FILE_PATH 或 WEREAD_CURL_STRING"
            )

    def _validate_and_log_user_identity(self):
        """验证并记录用户身份标识符"""
        ps_value = self.data.get('ps', 'N/A')
        pc_value = self.data.get('pc', 'N/A')
        app_id = self.data.get('appId', 'N/A')
        
        # 记录用户身份信息（用于调试）
        logging.info(
            f"🔍 用户 {self.user_name} 身份验证: "
            f"ps={ps_value[:8]}***, pc={pc_value[:8]}***, "
            f"appId={app_id[:8]}***"
        )
        
        # 验证关键身份字段是否存在
        if ps_value == 'N/A' or pc_value == 'N/A':
            logging.warning(
                f"⚠️ 用户 {self.user_name} 缺少关键身份标识符: "
                f"ps={ps_value}, pc={pc_value}"
            )
        
        # 保存用户特定的身份标识符，确保在整个会话期间保持不变
        self.user_ps = ps_value
        self.user_pc = pc_value
        self.user_app_id = app_id

    def _initialize_session_user_agent(self):
        """初始化会话级别的User-Agent"""
        if (self.config.human_simulation.enabled and
                self.config.human_simulation.rotate_user_agent):
            self.session_user_agent = UserAgentRotator.get_random_user_agent()
            logging.info(
                f"🔄 用户 {self.user_name} 会话User-Agent已设置: "
                f"{self.session_user_agent[:50]}..."
            )
        else:
            # 如果没有启用轮换，使用CURL中的User-Agent或保持空
            self.session_user_agent = self.headers.get('user-agent')

    async def start_reading_session(self) -> ReadingSession:
        """开始阅读会话"""
        user_info = f" (用户: {self.user_name})" if self.user_config else ""
        logging.info(f"🚀 微信读书阅读机器人启动{user_info}")
        logging.info(
            f"📋 配置信息: 阅读模式 {self.effective_reading_config.mode}, "
            f"目标时长 {self.effective_reading_config.target_duration} 分钟"
        )

        # 启动延迟
        startup_delay = RandomHelper.get_random_int_from_range(
            self.config.startup_delay
        )
        logging.info(f"⏳ 启动延迟 {startup_delay} 秒...")
        await asyncio.sleep(startup_delay)

        # 设置会话统计
        target_minutes = RandomHelper.get_random_int_from_range(
            self.effective_reading_config.target_duration
        )
        self.session_stats.start_time = datetime.now()
        self.session_stats.target_duration_minutes = target_minutes

        logging.info(f"🎯 本次目标阅读时长: {target_minutes} 分钟")

        # 刷新cookie
        if not await self._refresh_cookie():
            raise Exception("Cookie刷新失败，程序终止")

        # 开始阅读循环
        target_seconds = target_minutes * 60
        last_time = int(time.time()) - 30

        try:
            while self.session_stats.actual_duration_seconds < target_seconds:
                # 检查是否收到关闭信号
                from weread_bot.app.application import WeReadApplication
                if WeReadApplication._shutdown_requested:
                    logging.info("📡 收到关闭信号，结束阅读会话")
                    break

                try:
                    # 模拟人类行为：判断是否休息
                    if self.behavior_simulator.should_take_break():
                        break_duration = (
                            self.behavior_simulator.get_break_duration()
                        )
                        logging.info(f"☕ 休息一下... {break_duration} 秒")

                        await asyncio.sleep(break_duration)
                        self.session_stats.breaks_taken += 1
                        self.session_stats.total_break_time += break_duration
                        continue

                    # 模拟阅读请求
                    success, response_time = (
                        await self._simulate_reading_request(last_time)
                    )

                    if success:
                        self.session_stats.successful_reads += 1
                        last_time = int(time.time())

                        # 计算实际阅读时长
                        current_time = datetime.now()
                        duration_delta = (
                            current_time - self.session_stats.start_time
                        )
                        self.session_stats.actual_duration_seconds = int(
                            duration_delta.total_seconds()
                        )

                        progress_minutes = (
                            self.session_stats.actual_duration_seconds // 60
                        )
                        logging.info(
                            f"✅ 阅读成功，进度: {progress_minutes}分钟 / "
                            f"{target_minutes}分钟"
                        )
                    else:
                        self.session_stats.failed_reads += 1

                    # 记录响应时间
                    self.session_stats.response_times.append(response_time)

                    # 获取下次阅读间隔
                    interval = self.behavior_simulator.get_reading_interval(
                        self.effective_reading_config.reading_interval
                    )
                    await asyncio.sleep(interval)

                except Exception as e:
                    logging.error(f"❌ 阅读请求异常: {e}")
                    self.session_stats.failed_reads += 1
                    await asyncio.sleep(30)

            # 完成会话
            self.session_stats.end_time = datetime.now()
            logging.info("🎉 阅读任务完成！")

            # 发送通知
            if (self.config.notification.enabled and
                    self.config.notification.include_statistics):
                await self.notification_service.send_notification_async(
                    self.session_stats.get_statistics_summary()
                )

            return self.session_stats
        finally:
            await self.http_client.close()

    async def _simulate_reading_request(self,
                                        last_time: int) -> Tuple[bool, float]:
        """模拟阅读请求"""
        # 准备请求数据
        self.data.pop('s', None)

        # 使用智能阅读管理器获取下一个阅读位置
        book_id, chapter_id = self.reading_manager.get_next_reading_position()
        self.data['b'] = book_id
        self.data['c'] = chapter_id
        
        # 设置章节索引（ci），按照优先级：配置的索引值 > 自动计算的索引 > CURL提取的值
        chapter_ci = self.reading_manager.current_chapter_ci
        if chapter_ci is not None:
            self.data['ci'] = chapter_ci
            logging.debug(
                f"🔢 设置章节索引: ci={chapter_ci} (章节: {chapter_id})"
            )

        # 记录阅读内容
        if book_id not in self.session_stats.books_read:
            self.session_stats.books_read.append(book_id)
            # 记录书名
            book_name = self.reading_manager.book_names_map.get(
                book_id, f"未知书籍({book_id[:10]}...)"
            )
            if book_name not in self.session_stats.books_read_names:
                self.session_stats.books_read_names.append(book_name)
        if chapter_id not in self.session_stats.chapters_read:
            self.session_stats.chapters_read.append(chapter_id)

        # 确保用户身份标识符的正确性（关键修复）
        if hasattr(self, 'user_ps') and hasattr(self, 'user_pc'):
            self.data['ps'] = self.user_ps
            self.data['pc'] = self.user_pc
            if hasattr(self, 'user_app_id'):
                self.data['appId'] = self.user_app_id
            
            logging.debug(
                f"🔒 用户 {self.user_name} 身份确认: ps={self.user_ps[:10]}..., "
                f"pc={self.user_pc[:10]}..., book={book_id[:10]}..., "
                f"chapter={chapter_id[:10]}..."
            )

        # 更新时间戳
        current_time = int(time.time())
        self.data['ct'] = current_time
        self.data['rt'] = current_time - last_time
        self.data['ts'] = int(current_time * 1000) + random.randint(0, 1000)
        self.data['rn'] = random.randint(0, 1000)
        signature_string = (
            f"{self.data['ts']}{self.data['rn']}{self.KEY}"
        )
        self.data['sg'] = hashlib.sha256(
            signature_string.encode()
        ).hexdigest()
        self.data['s'] = self._calculate_hash(self._encode_data(self.data))

        # 使用会话级别的User-Agent（如果启用轮换）
        if (self.config.human_simulation.enabled and
                self.config.human_simulation.rotate_user_agent and
                self.session_user_agent):
            self.headers['user-agent'] = self.session_user_agent

        try:
            # 发送请求
            response_data, response_time = await self.http_client.post_json(
                self.READ_URL, self.data, self.headers, self.cookies
            )

            logging.debug(f"📕 响应数据: {response_data}")

            if 'succ' in response_data:
                if 'synckey' in response_data:
                    logging.debug(f"✅ 请求成功: {response_data}")
                    return True, response_time
                else:
                    logging.warning(
                        f"❌ 无synckey，尝试修复... 响应: {response_data}"
                    )
                    await self._fix_no_synckey()
                    return False, response_time
            else:
                logging.warning(
                    f"❌ 请求失败，可能Cookie过期: {response_data}"
                )
                logging.info(
                    f"🔍 失败的请求数据: book_id={self.data.get('b')}, "
                    f"chapter_id={self.data.get('c')}"
                )
                await self._refresh_cookie()
                return False, response_time

        except Exception as e:
            logging.error(f"❌ 请求失败: {e}")
            return False, 0.0

    async def _refresh_cookie(self) -> bool:
        """刷新cookie"""
        logging.info("🍪 刷新cookie...")

        try:
            response, _ = await self.http_client.post_raw(
                self.RENEW_URL,
                headers=self.headers,
                cookies=self.cookies,
                json_data=self.cookie_data
            )

            new_skey = response.cookies.get("wr_skey")

            if not new_skey:
                # 备用：从Set-Cookie解析
                set_cookie = response.headers.get("set-cookie", "")
                for cookie in set_cookie.split(','):
                    if "wr_skey" in cookie:
                        parts = cookie.split(';')[0]
                        if '=' in parts:
                            new_skey = parts.split('=', 1)[1].strip()
                            break

            if not new_skey:
                logging.error("❌ Cookie刷新失败，未找到wr_skey")
                return False

            self.cookies['wr_skey'] = new_skey
            logging.info(f"✅ Cookie刷新成功，新密钥: {new_skey[:8]}***")
            return True

        except Exception as e:
            logging.error(f"❌ Cookie刷新失败: {e}")

        return False

    async def _fix_no_synckey(self):
        """修复synckey问题

        代码引用: https://github.com/findmover/wxread
        """
        try:
            await self.http_client.post_raw(
                self.FIX_SYNCKEY_URL,
                headers=self.headers,
                cookies=self.cookies,
                json_data={"bookIds": ["3300060341"]}
            )
        except Exception as e:
            logging.error(f"❌ 修复synckey失败: {e}")

    @staticmethod
    def _encode_data(data: dict) -> str:
        """数据编码

        代码引用: https://github.com/findmover/wxread
        """
        encoded_pairs = [
            f"{k}={urllib.parse.quote(str(data[k]), safe='')}"
            for k in sorted(data.keys())
        ]
        return '&'.join(encoded_pairs)

    @staticmethod
    def _calculate_hash(input_string: str) -> str:
        """计算哈希值
        
        代码引用: https://github.com/findmover/wxread
        """
        _7032f5 = 0x15051505
        _cc1055 = _7032f5
        length = len(input_string)
        _19094e = length - 1

        while _19094e > 0:
            char_code = ord(input_string[_19094e])
            shift_amount = (length - _19094e) % 30
            _7032f5 = 0x7fffffff & (_7032f5 ^ char_code << shift_amount)

            prev_char_code = ord(input_string[_19094e - 1])
            prev_shift_amount = _19094e % 30
            _cc1055 = 0x7fffffff & (
                _cc1055 ^ prev_char_code << prev_shift_amount
            )
            _19094e -= 2

        return hex(_7032f5 + _cc1055)[2:].lower()


