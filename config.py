#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
集中管理服务器配置和全局设置
"""

import json
import os


class Config:
    """配置管理类"""

    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        """加载配置文件"""
        config_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'config.json'
        )

        default_config = {
            'server': {
                'host': '192.168.200.1',
                'port': 15097
            }
        }

        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    self._config = json.load(f)
            except Exception as e:
                print(f'加载配置文件失败: {e}, 使用默认配置')
                self._config = default_config
        else:
            self._config = default_config
            print('配置文件不存在, 使用默认配置')

    def get(self, key, default=None):
        """获取配置项"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    @property
    def host(self):
        return self.get('server.host', '192.168.200.1')

    @property
    def port(self):
        return self.get('server.port', 15097)

    @property
    def base_url(self):
        return f'http://{self.host}:{self.port}'


_config_instance = Config()

# 模块级别的快捷访问
host = _config_instance.host
port = _config_instance.port
base_url = _config_instance.base_url
get = _config_instance.get

# 保持向后兼容
config = _config_instance
