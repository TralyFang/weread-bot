#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核心模型与枚举的便捷导出。

推荐导入方式:
    from weread_bot.core import (
        WeReadConfig, ReadingConfig, NetworkConfig,
        HumanSimulationConfig, NotificationConfig,
        NotificationChannel, HackConfig, ScheduleConfig,
        DaemonConfig, LoggingConfig, UserConfig,
        BookInfo, ChapterInfo, SmartRandomConfig,
        ReadingSession,
        NotificationMethod, ReadingMode, StartupMode,
        VERSION, REPO,
    )
"""

from .constants import VERSION, REPO
from .enums import NotificationMethod, ReadingMode, StartupMode
from .models import (
    WeReadConfig,
    ReadingConfig,
    NetworkConfig,
    HumanSimulationConfig,
    NotificationConfig,
    NotificationChannel,
    HackConfig,
    ScheduleConfig,
    DaemonConfig,
    LoggingConfig,
    UserConfig,
    BookInfo,
    ChapterInfo,
    SmartRandomConfig,
    ReadingSession,
)

__all__ = [
    "VERSION",
    "REPO",
    "NotificationMethod",
    "ReadingMode",
    "StartupMode",
    "WeReadConfig",
    "ReadingConfig",
    "NetworkConfig",
    "HumanSimulationConfig",
    "NotificationConfig",
    "NotificationChannel",
    "HackConfig",
    "ScheduleConfig",
    "DaemonConfig",
    "LoggingConfig",
    "UserConfig",
    "BookInfo",
    "ChapterInfo",
    "SmartRandomConfig",
    "ReadingSession",
]


