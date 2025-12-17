#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据模型定义模块"""

from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

from weread_bot.core.constants import REPO, VERSION  # 使用内部导入避免循环依赖


@dataclass
class NetworkConfig:
    """网络配置"""
    timeout: int = 30
    retry_times: int = 3
    retry_delay: str = "5-15"
    rate_limit: int = 10


@dataclass
class ChapterInfo:
    """章节信息"""
    chapter_id: str
    chapter_index: Optional[int] = None


@dataclass
class BookInfo:
    """书籍信息"""
    name: str
    book_id: str
    chapters: List[str] = field(default_factory=list)  # 章节字符串列表
    chapter_infos: List[ChapterInfo] = field(default_factory=list)  # 新的章节信息格式


@dataclass
class SmartRandomConfig:
    """智能随机配置"""
    book_continuity: float = 0.8
    chapter_continuity: float = 0.7
    book_switch_cooldown: int = 300


@dataclass
class ScheduleConfig:
    """定时任务配置"""
    enabled: bool = False
    cron_expression: str = "0 */2 * * *"  # 每2小时执行一次
    timezone: str = "Asia/Shanghai"


@dataclass
class DaemonConfig:
    """守护进程配置"""
    enabled: bool = False
    session_interval: str = "120-180"  # 会话间隔（分钟）
    max_daily_sessions: int = 12  # 每日最大会话数


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "detailed"  # simple, detailed, json
    file: str = "logs/weread.log"
    max_size: str = "10MB"
    backup_count: int = 5
    console: bool = True


@dataclass
class ReadingConfig:
    """阅读配置"""
    mode: str = "smart_random"
    target_duration: str = "60-70"
    reading_interval: str = "25-35"
    use_curl_data_first: bool = True
    fallback_to_config: bool = True
    books: List[BookInfo] = field(default_factory=list)
    smart_random: SmartRandomConfig = field(default_factory=SmartRandomConfig)


@dataclass
class HumanSimulationConfig:
    """人类行为模拟配置"""
    enabled: bool = True
    reading_speed_variation: bool = True
    break_probability: float = 0.15
    break_duration: str = "30-180"
    rotate_user_agent: bool = True


@dataclass
class UserConfig:
    """用户配置"""
    name: str
    file_path: str = ""
    content: str = ""
    reading_overrides: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NotificationChannel:
    """通知通道配置"""
    name: str
    enabled: bool = True
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NotificationConfig:
    """通知配置"""
    enabled: bool = True
    include_statistics: bool = True
    channels: List[NotificationChannel] = field(default_factory=list)


@dataclass
class HackConfig:
    """Hack 配置"""
    # Cookie刷新时ql属性设置
    # 根据不同用户的环境，可能需要设置为True或False来确保cookie刷新正常工作
    cookie_refresh_ql: bool = False


@dataclass
class WeReadConfig:
    """微信读书配置主类"""
    # App 基本配置
    name: str = "WeReadBot"
    version: str = VERSION
    startup_mode: str = "immediate"
    startup_delay: str = "1-10"
    max_concurrent_users: int = 1

    # CURL 配置（单用户模式）
    curl_file_path: str = ""
    curl_content: str = ""

    # 多用户配置
    users: List[UserConfig] = field(default_factory=list)

    # 各模块配置
    reading: ReadingConfig = field(default_factory=ReadingConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    human_simulation: HumanSimulationConfig = field(
        default_factory=HumanSimulationConfig
    )
    notification: NotificationConfig = field(
        default_factory=NotificationConfig
    )
    hack: HackConfig = field(default_factory=HackConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    daemon: DaemonConfig = field(default_factory=DaemonConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    def get_startup_info(self) -> str:
        """获取启动信息摘要"""
        # 获取系统信息
        import platform

        # 构建启动信息
        startup_info = f"""
📚 微信读书阅读机器人

应用信息:
  📱 应用名称: {self.name}
  🔢 版本: {self.version}
  📦 仓库: {REPO}
  🐍 Python版本: {platform.python_version()}
  🖥️  系统: {platform.system()} {platform.release()}
  📁 工作目录: {Path.cwd()}

运行配置:
  🚀 启动模式: {self._get_startup_mode_desc()}
  ⏰ 启动延迟: {self.startup_delay} 秒
  📖 阅读模式: {self._get_reading_mode_desc()}
  📊 目标时长: {self.reading.target_duration} 分钟
  🔄 阅读间隔: {self.reading.reading_interval} 秒
  🎭 人类模拟: {'启用' if self.human_simulation.enabled else '禁用'}
  👥 最大并发用户: {self.max_concurrent_users}

网络配置:
  ⏱️  超时时间: {self.network.timeout} 秒
  🔄 重试次数: {self.network.retry_times} 次
  📈 请求限制: {self.network.rate_limit} 请求/分钟
  🕐 重试延迟: {self.network.retry_delay} 秒

通知配置:
  📢 通知状态: {'启用' if self.notification.enabled else '禁用'}
  📨 通知通道: {len([c for c in self.notification.channels if c.enabled])} 个启用
  📊 统计信息: {'包含' if self.notification.include_statistics else '不包含'}

数据源配置:
  📄 CURL文件: {self._get_curl_source_desc()}
  👥 用户配置: {len(self.users)} 个用户 {'(多用户模式)' if self.users else '(单用户模式)'}
  📚 配置书籍: {len(self.reading.books)} 本
  🎯 优先策略: {'CURL数据优先' if self.reading.use_curl_data_first else '配置数据优先'}
  🔄 回退策略: {'启用' if self.reading.fallback_to_config else '禁用'}

日志配置:
  📝 日志级别: {self.logging.level}
  📋 日志格式: {self.logging.format}
  💾 日志文件: {self.logging.file}
  📏 文件大小: {self.logging.max_size}
  🗂️  备份数量: {self.logging.backup_count} 个
  🖥️  控制台: {'启用' if self.logging.console else '禁用'}
"""

        # 如果是定时或守护进程模式，添加额外信息
        if self.startup_mode.lower() == "scheduled" and self.schedule.enabled:
            startup_info += (
                f"\n⏰ 定时任务: {self.schedule.cron_expression} "
                f"({self.schedule.timezone})"
            )

        if self.startup_mode.lower() == "daemon" and self.daemon.enabled:
            startup_info += (
                f"\n🔄 守护进程: 会话间隔 {self.daemon.session_interval} 分钟，"
                f"每日最大 {self.daemon.max_daily_sessions} 次会话"
            )

        return startup_info

    def _get_startup_mode_desc(self) -> str:
        """获取启动模式描述"""
        mode_map = {
            "immediate": "立即执行",
            "scheduled": "定时执行",
            "daemon": "守护进程"
        }
        return mode_map.get(self.startup_mode.lower(), self.startup_mode)

    def _get_reading_mode_desc(self) -> str:
        """获取阅读模式描述"""
        mode_map = {
            "smart_random": "智能随机",
            "sequential": "顺序阅读",
            "pure_random": "纯随机"
        }
        return mode_map.get(self.reading.mode.lower(), self.reading.mode)

    def _get_curl_source_desc(self) -> str:
        """获取CURL数据源描述"""
        if self.curl_file_path:
            return f"文件: {self.curl_file_path}"
        elif self.curl_content:
            return "环境变量 (WEREAD_CURL_STRING)"
        else:
            return "未配置"


@dataclass
class ReadingSession:
    """阅读会话统计"""
    user_name: str = "默认用户"
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    target_duration_minutes: int = 0
    actual_duration_seconds: int = 0
    successful_reads: int = 0
    failed_reads: int = 0
    books_read: List[str] = field(default_factory=list)  # 存储书籍ID
    books_read_names: List[str] = field(default_factory=list)  # 存储书名
    chapters_read: List[str] = field(default_factory=list)
    breaks_taken: int = 0
    total_break_time: int = 0
    response_times: List[float] = field(default_factory=list)

    @property
    def average_response_time(self) -> float:
        """计算平均响应时间"""
        if self.response_times:
            return sum(self.response_times) / len(self.response_times)
        return 0.0

    @property
    def success_rate(self) -> float:
        """计算成功率"""
        total = self.successful_reads + self.failed_reads
        return (self.successful_reads / total * 100) if total > 0 else 0.0

    @property
    def actual_duration_formatted(self) -> str:
        """格式化实际时长"""
        minutes = self.actual_duration_seconds // 60
        seconds = self.actual_duration_seconds % 60
        return f"{minutes}分{seconds}秒"

    def get_statistics_summary(self) -> str:
        """获取统计摘要"""
        books_info = (
            ', '.join(set(self.books_read_names))
            if self.books_read_names else '无书名信息'
        )
        return f"""📊 微信读书自动阅读统计报告
👤 用户名称: {self.user_name}
⏰ 开始时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}
⏱️ 实际阅读: {self.actual_duration_formatted}
🎯 目标时长: {self.target_duration_minutes}分钟
✅ 成功请求: {self.successful_reads}次
❌ 失败请求: {self.failed_reads}次
📈 成功率: {self.success_rate:.1f}%
📚 阅读书籍: {len(set(self.books_read))}本 ({books_info})
📄 阅读章节: {len(set(self.chapters_read))}个
☕ 休息次数: {self.breaks_taken}次 (共{self.total_break_time}秒)
🚀 平均响应: {self.average_response_time:.2f}秒

🎉 本次阅读任务完成！"""

