#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""枚举类型定义模块"""

from enum import Enum


class NotificationMethod(Enum):
    """通知方式枚举"""
    PUSHPLUS = "pushplus"
    TELEGRAM = "telegram"
    WXPUSHER = "wxpusher"
    APPRISE = "apprise"
    BARK = "bark"
    NTFY = "ntfy"
    FEISHU = "feishu"
    WEWORK = "wework"
    DINGTALK = "dingtalk"
    GOTIFY = "gotify"
    SERVERCHAN3 = "serverchan3"
    PUSHDEER = "pushdeer"


class ReadingMode(Enum):
    """阅读模式枚举"""
    SEQUENTIAL = "sequential"
    SMART_RANDOM = "smart_random"
    PURE_RANDOM = "pure_random"


class StartupMode(Enum):
    """启动模式枚举"""
    IMMEDIATE = "immediate"
    SCHEDULED = "scheduled"
    DAEMON = "daemon"

