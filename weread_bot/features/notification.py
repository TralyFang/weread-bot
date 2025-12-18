#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通知服务模块"""

import json
import time
import random
import logging
import urllib.parse
import asyncio
from typing import Dict, Any

import requests

from weread_bot.core import NotificationConfig, NotificationChannel

class NotificationService:
    """通知服务"""

    def __init__(self, config: NotificationConfig):
        self.config = config

    def send_notification(self, message: str) -> bool:
        """发送通知"""
        if not self.config.enabled:
            return True

        success_count = 0
        total_channels = len([c for c in self.config.channels if c.enabled])

        if total_channels == 0:
            logging.warning("⚠️ 没有启用的通知通道")
            return True

        for channel in self.config.channels:
            if channel.enabled:
                try:
                    if self._send_notification_to_channel(message, channel):
                        success_count += 1
                        logging.info(f"✅ 通道 {channel.name} 通知发送成功")
                    else:
                        logging.warning(f"⚠️ 通道 {channel.name} 通知发送失败")
                except Exception as e:
                    logging.error(f"❌ 通道 {channel.name} 通知发送异常: {e}")

        logging.info(f"📊 通知发送完成: {success_count}/{total_channels} 个通道成功")
        return success_count > 0

    async def send_notification_async(self, message: str) -> bool:
        """在线程池中异步发送通知，避免阻塞事件循环"""
        return await asyncio.to_thread(self.send_notification, message)

    def _send_notification_to_channel(
        self, message: str, channel: NotificationChannel
    ) -> bool:
        """发送通知到特定通道"""
        try:
            if channel.name == "pushplus":
                return self._send_pushplus(message, channel.config)
            elif channel.name == "telegram":
                return self._send_telegram(message, channel.config)
            elif channel.name == "wxpusher":
                return self._send_wxpusher(message, channel.config)
            elif channel.name == "apprise":
                return self._send_apprise(message, channel.config)
            elif channel.name == "bark":
                return self._send_bark(message, channel.config)
            elif channel.name == "ntfy":
                return self._send_ntfy(message, channel.config)
            elif channel.name == "feishu":
                return self._send_feishu(message, channel.config)
            elif channel.name == "wework":
                return self._send_wework(message, channel.config)
            elif channel.name == "dingtalk":
                return self._send_dingtalk(message, channel.config)
            elif channel.name == "gotify":
                return self._send_gotify(message, channel.config)
            elif channel.name == "serverchan3":
                return self._send_serverchan3(message, channel.config)
            elif channel.name == "pushdeer":
                return self._send_pushdeer(message, channel.config)
            else:
                logging.warning(f"⚠️ 未知的通知通道: {channel.name}")
                return False
        except Exception as e:
            logging.error(f"❌ 通道 {channel.name} 通知发送失败: {e}")
            return False

    def _send_pushplus(self, message: str, config: Dict[str, Any]) -> bool:
        """发送PushPlus通知"""
        if not config.get("token"):
            logging.error("❌ PushPlus token未配置")
            return False

        url = "https://www.pushplus.plus/send"
        data = {
            "token": config["token"],
            "title": "微信读书自动阅读报告",
            "content": message
        }

        return self._send_http_notification(url, data, "PushPlus")

    def _send_telegram(self, message: str, config: Dict[str, Any]) -> bool:
        """发送Telegram通知"""
        if (not config.get("bot_token") or not config.get("chat_id")):
            logging.error("❌ Telegram配置不完整")
            return False

        url = (f"https://api.telegram.org/bot"
               f"{config['bot_token']}/sendMessage")
        data = {
            "chat_id": config["chat_id"],
            "text": message
        }

        # 设置代理
        proxies = {}
        proxy_config = config.get("proxy", {})
        if proxy_config.get("http"):
            proxies['http'] = proxy_config["http"]
        if proxy_config.get("https"):
            proxies['https'] = proxy_config["https"]

        return self._send_http_notification(url, data, "Telegram", proxies)

    def _send_wxpusher(self, message: str, config: Dict[str, Any]) -> bool:
        """发送WxPusher通知"""
        if not config.get("spt"):
            logging.error("❌ WxPusher SPT未配置")
            return False

        # 使用极简方式
        url = (f"https://wxpusher.zjiecode.com/api/send/message/"
               f"{config['spt']}/"
               f"{urllib.parse.quote(message)}")

        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            logging.info("✅ WxPusher通知发送成功")
            return True
        except Exception as e:
            logging.error(f"❌ WxPusher通知发送失败: {e}")
            return False

    def _send_http_notification(self, url: str, data: dict,
                                service_name: str,
                                proxies: dict = None, headers: dict = None) -> bool:
        """发送HTTP通知"""
        max_retries = 3

        for attempt in range(max_retries):
            try:
                if service_name == "Telegram":
                    response = requests.post(
                        url, json=data, proxies=proxies, timeout=30
                    )
                else:
                    # 使用自定义headers或默认headers
                    request_headers = headers if headers else {'Content-Type': 'application/json'}
                    response = requests.post(
                        url,
                        data=json.dumps(data).encode('utf-8'),
                        headers=request_headers,
                        timeout=10
                    )

                response.raise_for_status()
                logging.info(f"✅ {service_name}通知发送成功")
                return True

            except Exception as e:
                logging.error(
                    f"❌ {service_name}通知发送失败 "
                    f"(尝试 {attempt + 1}/{max_retries}): {e}"
                )
                if attempt < max_retries - 1:
                    time.sleep(random.randint(5, 15))

        return False

    def _send_apprise(self, message: str, config: Dict[str, Any]) -> bool:
        """发送Apprise通知"""
        if not config.get("url"):
            logging.error("❌ Apprise URL未配置")
            return False

        try:
            # 尝试导入apprise库
            try:
                import apprise
            except ImportError:
                logging.error("❌ Apprise库未安装，请执行: pip install apprise")
                return False

            # 创建Apprise对象
            apobj = apprise.Apprise()

            # 添加通知服务
            if not apobj.add(config["url"]):
                logging.error("❌ Apprise URL格式无效")
                return False

            # 发送通知
            if apobj.notify(
                title="微信读书自动阅读报告",
                body=message
            ):
                logging.info("✅ Apprise通知发送成功")
                return True
            else:
                logging.error("❌ Apprise通知发送失败")
                return False

        except Exception as e:
            logging.error(f"❌ Apprise通知发送失败: {e}")
            return False

    def _send_bark(self, message: str, config: Dict[str, Any]) -> bool:
        """发送Bark通知"""
        if not config.get("server") or not config.get("device_key"):
            logging.error("❌ Bark配置不完整（需要server和device_key）")
            return False

        # 构建Bark URL
        bark_url = (f"{config['server'].rstrip('/')}/"
                    f"{config['device_key']}")

        # 准备数据
        data = {
            "title": "微信读书自动阅读报告",
            "body": message
        }

        # 添加音效（如果配置了）
        if config.get("sound"):
            data["sound"] = config["sound"]

        return self._send_http_notification(bark_url, data, "Bark")

    def _send_ntfy(self, message: str, config: Dict[str, Any]) -> bool:
        """发送Ntfy通知"""
        if not config.get("server") or not config.get("topic"):
            logging.error("❌ Ntfy配置不完整（需要server和topic）")
            return False

        # 构建Ntfy URL
        ntfy_url = (f"{config['server'].rstrip('/')}/"
                    f"{config['topic']}")

        try:
            # 准备请求头
            headers = {
                "Content-Type": "text/plain; charset=utf-8",
                "Title": "微信读书自动阅读报告"
            }

            # 添加认证token（如果配置了）
            if config.get("token"):
                headers["Authorization"] = f"Bearer {config['token']}"

            # 发送POST请求
            response = requests.post(
                ntfy_url,
                data=message.encode('utf-8'),
                headers=headers,
                timeout=10
            )

            response.raise_for_status()
            logging.info("✅ Ntfy通知发送成功")
            return True

        except Exception as e:
            logging.error(f"❌ Ntfy通知发送失败: {e}")
            return False

    def _send_feishu(self, message: str, config: Dict[str, Any]) -> bool:
        """发送飞书通知"""
        if not config.get("webhook_url"):
            logging.error("❌ 飞书Webhook URL未配置")
            return False

        # 飞书支持两种消息格式：text和rich_text
        msg_type = config.get("msg_type", "text")
        
        if msg_type == "rich_text":
            # 富文本格式
            data = {
                "msg_type": "post",
                "content": {
                    "post": {
                        "zh_cn": {
                            "title": "微信读书自动阅读报告",
                            "content": [
                                [
                                    {
                                        "tag": "text",
                                        "text": message
                                    }
                                ]
                            ]
                        }
                    }
                }
            }
        else:
            # 纯文本格式
            data = {
                "msg_type": "text",
                "content": {
                    "text": f"微信读书自动阅读报告\n\n{message}"
                }
            }

        return self._send_http_notification(config["webhook_url"], data, "飞书")

    def _send_wework(self, message: str, config: Dict[str, Any]) -> bool:
        """发送企业微信通知"""
        if not config.get("webhook_url"):
            logging.error("❌ 企业微信Webhook URL未配置")
            return False

        # 企业微信支持text、markdown、news等格式
        msg_type = config.get("msg_type", "text")
        
        if msg_type == "markdown":
            # Markdown格式
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "content": f"## 微信读书自动阅读报告\n\n{message}"
                }
            }
        elif msg_type == "news":
            # 图文消息格式
            data = {
                "msgtype": "news",
                "news": {
                    "articles": [
                        {
                            "title": "微信读书自动阅读报告",
                            "description": message[:200] + "..." if len(message) > 200 else message,
                            "url": "https://weread.qq.com"
                        }
                    ]
                }
            }
        else:
            # 纯文本格式
            data = {
                "msgtype": "text",
                "text": {
                    "content": f"微信读书自动阅读报告\n\n{message}"
                }
            }

        return self._send_http_notification(config["webhook_url"], data, "企业微信")

    def _send_dingtalk(self, message: str, config: Dict[str, Any]) -> bool:
        """发送钉钉通知"""
        if not config.get("webhook_url"):
            logging.error("❌ 钉钉Webhook URL未配置")
            return False

        # 钉钉支持text、markdown、link等格式
        msg_type = config.get("msg_type", "text")
        
        if msg_type == "markdown":
            # Markdown格式
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "title": "微信读书自动阅读报告",
                    "text": f"## 微信读书自动阅读报告\n\n{message}"
                }
            }
        elif msg_type == "link":
            # 链接消息格式
            data = {
                "msgtype": "link",
                "link": {
                    "text": message[:200] + "..." if len(message) > 200 else message,
                    "title": "微信读书自动阅读报告",
                    "messageUrl": "https://weread.qq.com"
                }
            }
        else:
            # 纯文本格式
            data = {
                "msgtype": "text",
                "text": {
                    "content": f"微信读书自动阅读报告\n\n{message}"
                }
            }

        return self._send_http_notification(config["webhook_url"], data, "钉钉")

    def _send_gotify(self, message: str, config: Dict[str, Any]) -> bool:
        """发送Gotify通知"""
        if not config.get("server") or not config.get("token"):
            logging.error("❌ Gotify服务器地址或令牌未配置")
            return False

        # 构建Gotify API URL
        server = config["server"].rstrip("/")
        url = f"{server}/message"
        
        # 准备请求数据
        data = {
            "message": message,
            "priority": config.get("priority", 5),  # 默认优先级为5
            "title": config.get("title", "WeRead Bot 通知")
        }

        # 准备请求头
        headers = {
            "Content-Type": "application/json",
            "X-Gotify-Key": config["token"]
        }

        return self._send_http_notification(url, data, "Gotify", headers=headers)

    def _send_serverchan3(self, message: str, config: Dict[str, Any]) -> bool:
        """发送Server酱³通知"""
        if not config.get("uid") or not config.get("sendkey"):
            logging.error("❌ Server酱³ UID或SendKey未配置")
            return False

        # 构建Server酱³ API URL
        uid = config["uid"]
        sendkey = config["sendkey"]
        url = f"https://{uid}.push.ft07.com/send/{sendkey}.send"

        # 准备请求数据
        data = {
            "text": "WeRead Bot 通知",
            "desp": message
        }

        # 添加可选参数
        if config.get("tags"):
            data["tags"] = config["tags"]
        if config.get("short"):
            data["short"] = config["short"]

        return self._send_http_notification(url, data, "Server酱³")

    def _send_pushdeer(self, message: str, config: Dict[str, Any]) -> bool:
        """发送PushDeer通知"""
        if not config.get("pushkey"):
            logging.error("❌ PushDeer PushKey未配置")
            return False

        url = "https://api2.pushdeer.com/message/push"

        # 准备请求数据
        data = {
            "pushkey": config["pushkey"],
            "text": "WeRead Bot 通知",
            "desp": message,
            "type": config.get("type", "markdown")
        }

        return self._send_http_notification(url, data, "PushDeer")

