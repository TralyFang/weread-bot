#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CURL命令解析器模块"""

import re
import json
import logging
from typing import Dict, Any, List, Tuple


class CurlParser:
    """CURL命令解析器"""

    @staticmethod
    def parse_curl_command(curl_command: str) -> Tuple[
        Dict[str, str], Dict[str, str], Dict[str, Any]
    ]:
        """
        提取bash接口中的headers、cookies和请求数据
        支持 -H 'Cookie: xxx' 和 -b 'xxx' 两种方式的cookie提取
        支持 --data-raw 'json' 方式的请求数据提取
        """
        headers_temp = {}

        # 提取 headers
        for match in re.findall(r"-H '([^:]+): ([^']+)'", curl_command):
            headers_temp[match[0]] = match[1]

        # 提取 cookies
        cookies = {}

        # 从 -H 'Cookie: xxx' 提取
        cookie_header = next((v for k, v in headers_temp.items()
                             if k.lower() == 'cookie'), '')

        # 从 -b 'xxx' 提取
        cookie_b = re.search(r"-b '([^']+)'", curl_command)
        cookie_string = cookie_b.group(1) if cookie_b else cookie_header

        # 解析 cookie 字符串
        if cookie_string:
            for cookie in cookie_string.split('; '):
                if '=' in cookie:
                    key, value = cookie.split('=', 1)
                    cookies[key.strip()] = value.strip()

        # 移除 headers 中的 Cookie
        headers = {
            k: v for k, v in headers_temp.items()
            if k.lower() != 'cookie'
        }

        # 提取请求数据
        request_data = {}
        data_match = re.search(r"--data-raw '([^']+)'", curl_command)
        if data_match:
            try:
                request_data = json.loads(data_match.group(1))
                logging.debug(f"✅ 从CURL命令提取到请求数据: {request_data}")
            except json.JSONDecodeError as e:
                logging.warning(f"⚠️ 解析请求数据JSON失败: {e}")
                request_data = {}

        return headers, cookies, request_data

    @staticmethod
    def validate_curl_headers(headers: Dict[str, str],
                             cookies: Dict[str, str],
                             request_data: Dict[str, Any],
                             user_name: str = "default") -> Tuple[bool, List[str]]:
        """
        验证 CURL headers 和 cookies 的合法性

        Args:
            headers: 解析出的 headers
            cookies: 解析出的 cookies
            request_data: 解析出的请求数据
            user_name: 用户名称（用于日志）

        Returns:
            Tuple[bool, List[str]]: (是否有效, 错误信息列表)
        """
        errors = []
        warnings = []

        # 1. 验证必需的 cookies
        required_cookies = ['wr_skey']
        missing_cookies = [cookie for cookie in required_cookies if cookie not in cookies]
        if missing_cookies:
            errors.append(f"缺少必需的认证 cookies: {', '.join(missing_cookies)}")

        # 2. 验证 wr_skey 的格式（应该是一个较长的字符串）
        if 'wr_skey' in cookies:
            skey_value = cookies['wr_skey']
            if len(skey_value) < 8:
                errors.append(f"wr_skey 长度异常: {len(skey_value)} 字符，可能无效")
            else:
                warnings.append(f"wr_skey 验证通过: {skey_value[:8]}***")

        # 3. 验证 User-Agent
        user_agent = headers.get('user-agent', headers.get('User-Agent', ''))
        if not user_agent:
            errors.append("缺少 User-Agent header")
        elif 'mozilla' not in user_agent.lower():
            warnings.append(f"User-Agent 可能异常: {user_agent[:50]}...")
        else:
            warnings.append(f"User-Agent 验证通过: {user_agent.split(' ')[0]}...")

        # 4. 验证请求数据中的必需字段
        required_data_fields = ['appId', 'ps', 'pc']
        missing_fields = [field for field in required_data_fields if field not in request_data]
        if missing_fields:
            errors.append(f"请求数据中缺少必需字段: {', '.join(missing_fields)}")

        # 5. 验证请求数据字段格式
        for field in required_data_fields:
            if field in request_data:
                value = str(request_data[field])
                if len(value) < 4:
                    errors.append(f"字段 {field} 长度异常: {value}")
                else:
                    warnings.append(f"字段 {field} 验证通过: {value[:8]}***")

        # 6. 验证书籍和章节字段（如果存在）
        if 'b' in request_data and 'c' in request_data:
            book_id = str(request_data['b'])
            chapter_id = str(request_data['c'])
            if len(book_id) < 10 or len(chapter_id) < 10:
                warnings.append(f"书籍或章节ID可能异常: book={book_id[:10]}..., chapter={chapter_id[:10]}...")
            else:
                warnings.append(f"书籍和章节ID验证通过: book={book_id[:10]}..., chapter={chapter_id[:10]}...")

        # 记录验证结果
        # if warnings:
        #     for warning in warnings:
        #         logging.info(f"🔍 用户 {user_name} 验证提示: {warning}")

        if errors:
            for error in errors:
                logging.error(f"❌ 用户 {user_name} 验证错误: {error}")
            return False, errors

        logging.info(f"✅ 用户 {user_name} CURL 配置验证通过")
        return True, []

