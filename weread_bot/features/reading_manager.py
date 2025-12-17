#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阅读管理器模块"""

import time
import random
import logging
from typing import Optional, Tuple

from weread_bot.core import ReadingConfig, ReadingMode
from weread_bot.infra import RandomHelper


class SmartReadingManager:
    """智能阅读管理器"""

    def __init__(self, reading_config: ReadingConfig):
        self.config = reading_config
        self.current_book_id = ""
        self.current_book_name = ""
        self.current_chapter_id = ""
        self.current_chapter_ci = None  # 当前章节的索引ID
        self.current_book_chapters = []
        self.current_chapter_index = 0
        self.last_book_switch_time = 0
        
        # 创建书籍ID到章节的映射（保持向后兼容）
        self.book_chapters_map = {
            book.book_id: book.chapters for book in reading_config.books
        }
        # 创建书籍ID到书名的映射
        self.book_names_map = {
            book.book_id: book.name for book in reading_config.books
        }
        # 创建书籍ID到章节信息的映射
        self.book_chapter_infos_map = {
            book.book_id: book.chapter_infos for book in reading_config.books
        }
        # 创建章节ID到章节索引的映射
        self.chapter_index_map = {}
        for book in reading_config.books:
            for chapter_info in book.chapter_infos:
                if chapter_info.chapter_index is not None:
                    self.chapter_index_map[chapter_info.chapter_id] = chapter_info.chapter_index

    def get_chapter_index(self, chapter_id: str, curl_ci: Optional[int] = None) -> Optional[int]:
        """
        获取章节索引，按照优先级：配置的索引值 > 自动计算的索引 > CURL提取的值
        
        Args:
            chapter_id: 章节ID
            curl_ci: 从CURL提取的章节索引
        
        Returns:
            章节索引，如果都没有则返回None
        """
        # 优先级1：配置的索引值
        if chapter_id in self.chapter_index_map:
            return self.chapter_index_map[chapter_id]
        
        # 优先级2：CURL提取的值
        if curl_ci is not None:
            return curl_ci
        
        # 优先级3：自动计算的索引（当前章节在列表中的位置）
        if self.current_book_chapters and chapter_id in self.current_book_chapters:
            return self.current_book_chapters.index(chapter_id)
        
        return None

    def set_curl_data(self, book_id: str, chapter_id: str):
        """设置从CURL提取的数据作为起点"""
        book_name = self.book_names_map.get(
            book_id, f"未知书籍({book_id[:10]}...)"
        )
        logging.info(f"🔍 尝试设置CURL数据: 书籍={book_name}, 章节={chapter_id}")
        
        # 显示已配置的书籍信息
        if self.book_names_map:
            book_list = [
                f"{name}({book_id[:10]}...)" 
                for book_id, name in self.book_names_map.items()
            ]
            logging.info(f"🔍 当前配置的书籍: {', '.join(book_list)}")

        if not book_id or not chapter_id:
            logging.warning("⚠️ CURL数据为空，使用配置数据")
            return self._fallback_to_config()

        if self.config.use_curl_data_first:
            # 验证CURL数据的有效性
            if book_id in self.book_chapters_map:
                chapters = self.book_chapters_map[book_id]
                if chapter_id in chapters:
                    self.current_book_id = book_id
                    self.current_book_name = self.book_names_map.get(
                        book_id, "未知书籍"
                    )
                    self.current_chapter_id = chapter_id
                    self.current_book_chapters = chapters
                    self.current_chapter_index = chapters.index(chapter_id)
                    # 设置章节索引（ci），按优先级处理
                    self.current_chapter_ci = self.get_chapter_index(chapter_id)
                    logging.info(
                        f"✅ 使用CURL数据作为阅读起点: "
                        f"书籍《{self.current_book_name}》, 章节 {chapter_id}, "
                        f"索引 {self.current_chapter_ci if self.current_chapter_ci is not None else 'N/A'}"
                    )
                    return True
                else:
                    logging.warning(
                        f"⚠️ CURL章节 {chapter_id} 不在书籍《{book_name}》中"
                    )
                    # 尝试将章节添加到现有书籍
                    if self._add_chapter_to_book(book_id, chapter_id):
                        return True
            else:
                logging.warning(f"⚠️ CURL书籍《{book_name}》不在配置中")
                # 尝试添加新的书籍-章节组合
                if self._add_new_book_chapter(book_id, chapter_id):
                    return True

        # 回退到配置数据
        return self._fallback_to_config()

    def _add_chapter_to_book(self, book_id: str, chapter_id: str) -> bool:
        """将章节添加到现有书籍中"""
        if book_id in self.book_chapters_map:
            self.book_chapters_map[book_id].append(chapter_id)
            self.current_book_id = book_id
            self.current_book_name = self.book_names_map.get(book_id, "未知书籍")
            self.current_chapter_id = chapter_id
            self.current_book_chapters = self.book_chapters_map[book_id]
            self.current_chapter_index = len(self.current_book_chapters) - 1
            # 设置章节索引
            self.current_chapter_ci = self.get_chapter_index(chapter_id)
            logging.info(
                f"✅ 已将章节 {chapter_id} 添加到书籍《{self.current_book_name}》, "
                f"索引 {self.current_chapter_ci if self.current_chapter_ci is not None else 'N/A'}"
            )
            return True
        return False

    def _add_new_book_chapter(self, book_id: str, chapter_id: str) -> bool:
        """添加新的书籍-章节组合"""
        book_name = f"动态书籍({book_id[:10]}...)"
        self.book_chapters_map[book_id] = [chapter_id]
        self.book_names_map[book_id] = book_name
        self.current_book_id = book_id
        self.current_book_name = book_name
        self.current_chapter_id = chapter_id
        self.current_book_chapters = [chapter_id]
        self.current_chapter_index = 0
        # 设置章节索引
        self.current_chapter_ci = self.get_chapter_index(chapter_id)
        logging.info(
            f"✅ 已添加新的书籍-章节组合: 《{book_name}》 -> {chapter_id}, "
            f"索引 {self.current_chapter_ci if self.current_chapter_ci is not None else 'N/A'}"
        )
        return True

    def _fallback_to_config(self) -> bool:
        """回退到配置数据"""
        if self.config.fallback_to_config and self.book_chapters_map:
            first_book = list(self.book_chapters_map.keys())[0]
            first_book_name = self.book_names_map.get(first_book, "未知书籍")
            self._switch_to_book(first_book)
            logging.info(f"✅ 回退到配置数据: 书籍《{first_book_name}》")
            return True

        logging.error("❌ 无法初始化阅读数据：既没有有效的CURL数据，也没有配置数据")
        return False

    def get_next_reading_position(self) -> Tuple[str, str]:
        """获取下一个阅读位置"""
        mode = ReadingMode(self.config.mode)

        if mode == ReadingMode.SMART_RANDOM:
            return self._smart_random_position()
        elif mode == ReadingMode.SEQUENTIAL:
            return self._sequential_position()
        else:  # PURE_RANDOM
            return self._pure_random_position()

    def _smart_random_position(self) -> Tuple[str, str]:
        """智能随机选择位置"""
        logging.debug(
            f"🔍 智能随机模式 - 当前书籍: "
            f"《{self.current_book_name}》({self.current_book_id[:10]}...), "
            f"当前章节: {self.current_chapter_id}"
        )

        # 确保有有效的当前状态
        if not self.current_book_id or not self.current_book_chapters:
            logging.warning("⚠️ 智能随机模式缺少有效状态，回退到配置数据")
            if not self._fallback_to_config():
                # 如果回退也失败，使用纯随机模式
                return self._pure_random_position()

        current_time = time.time()

        # 检查是否应该换书（考虑冷却时间）
        should_switch_book = (
            current_time - self.last_book_switch_time >
            self.config.smart_random.book_switch_cooldown and
            random.random() > self.config.smart_random.book_continuity
        )

        if should_switch_book and len(self.book_chapters_map) > 1:
            # 随机选择其他书籍
            other_books = [
                bid for bid in self.book_chapters_map.keys()
                if bid != self.current_book_id
            ]
            new_book_id = random.choice(other_books)
            self._switch_to_book(new_book_id)
            self.last_book_switch_time = current_time
            new_book_name = self.book_names_map.get(new_book_id, "未知书籍")
            logging.info(f"📚 智能换书: 《{new_book_name}》")

        # 检查是否应该跳章节
        should_skip_chapter = (
            random.random() > self.config.smart_random.chapter_continuity
        )

        if should_skip_chapter:
            # 随机选择当前书籍的其他章节
            if len(self.current_book_chapters) > 1:
                self.current_chapter_index = random.randint(
                    0, len(self.current_book_chapters) - 1
                )
                self.current_chapter_id = self.current_book_chapters[
                    self.current_chapter_index
                ]
                # 更新章节索引
                self.current_chapter_ci = self.get_chapter_index(self.current_chapter_id)
                logging.info(f"📄 智能跳章节: {self.current_chapter_id}, "
                           f"索引 {self.current_chapter_ci if self.current_chapter_ci is not None else 'N/A'}")
            else:
                logging.debug("📄 当前书籍只有一个章节，无法跳章节")
        else:
            # 顺序阅读下一章节
            self._next_chapter()

        result = (self.current_book_id, self.current_chapter_id)
        logging.debug(
            f"🔍 智能随机选择结果: 书籍=《{self.current_book_name}》"
            f"({result[0][:10]}...), 章节={result[1]}"
        )
        return result

    def _sequential_position(self) -> Tuple[str, str]:
        """顺序阅读位置"""
        self._next_chapter()
        return self.current_book_id, self.current_chapter_id

    def _pure_random_position(self) -> Tuple[str, str]:
        """纯随机位置"""
        # 随机选择书籍
        book_id = random.choice(list(self.book_chapters_map.keys()))
        # 随机选择章节
        chapters = self.book_chapters_map[book_id]
        chapter_id = random.choice(chapters)

        self.current_book_id = book_id
        self.current_chapter_id = chapter_id
        self.current_book_chapters = chapters

        return book_id, chapter_id

    def _switch_to_book(self, book_id: str):
        """切换到指定书籍"""
        if book_id in self.book_chapters_map:
            self.current_book_id = book_id
            self.current_book_name = self.book_names_map.get(book_id, "未知书籍")
            self.current_book_chapters = self.book_chapters_map[book_id]
            self.current_chapter_index = 0
            self.current_chapter_id = self.current_book_chapters[0]
            # 更新章节索引
            self.current_chapter_ci = self.get_chapter_index(self.current_chapter_id)

    def _next_chapter(self):
        """移动到下一章节"""
        if not self.current_book_chapters:
            return

        self.current_chapter_index += 1

        # 如果超出当前书籍章节范围，切换到下一本书
        if self.current_chapter_index >= len(self.current_book_chapters):
            book_ids = list(self.book_chapters_map.keys())
            current_book_index = book_ids.index(self.current_book_id)

            # 切换到下一本书，如果是最后一本则回到第一本
            next_book_index = (current_book_index + 1) % len(book_ids)
            next_book_id = book_ids[next_book_index]

            self._switch_to_book(next_book_id)
            next_book_name = self.book_names_map.get(next_book_id, "未知书籍")
            logging.info(f"📚 顺序换书: 《{next_book_name}》")
        else:
            self.current_chapter_id = self.current_book_chapters[
                self.current_chapter_index
            ]
            # 更新章节索引
            self.current_chapter_ci = self.get_chapter_index(self.current_chapter_id)


class HumanBehaviorSimulator:
    """人类行为模拟器"""

    def __init__(self, config):
        from weread_bot.core import HumanSimulationConfig
        self.config: HumanSimulationConfig = config
        self.last_speed_change = 0
        self.current_speed_factor = 1.0

    def should_take_break(self) -> bool:
        """判断是否应该休息"""
        if not self.config.enabled:
            return False
        return random.random() < self.config.break_probability

    def get_break_duration(self) -> int:
        """获取休息时长"""
        return RandomHelper.get_random_int_from_range(
            self.config.break_duration
        )

    def get_reading_interval(self, base_interval: str) -> float:
        """获取阅读间隔（考虑速度变化）"""
        base_time = RandomHelper.get_random_from_range(base_interval)

        if self.config.enabled and self.config.reading_speed_variation:
            # 每30秒左右改变一次阅读速度
            current_time = time.time()
            if current_time - self.last_speed_change > 30:
                self.current_speed_factor = random.uniform(0.8, 1.3)
                self.last_speed_change = current_time

            return base_time * self.current_speed_factor

        return base_time

