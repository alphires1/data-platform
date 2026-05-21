#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据平台 - 数据工具类

统一管理所有文件读写操作，单例模式
"""

import json
import os
import re
import time
from datetime import datetime


class DataTools:
    """数据工具类 - 统一管理所有文件读写操作"""

    _instance = None
    _DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    _USER_DATA_FILE = os.path.join(_DATA_DIR, 'user_data.json')
    _SCHEDULE_FILE = os.path.join(_DATA_DIR, '班表.xlsx')

    _schedule_cache = None
    _schedule_cache_time = 0
    _CACHE_DURATION = 300  # 5分钟缓存

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._ensure_data_dir()
            cls._instance._ensure_user_data_file()
        return cls._instance

    def _ensure_data_dir(self):
        """确保数据目录存在"""
        if not os.path.exists(self._DATA_DIR):
            os.makedirs(self._DATA_DIR)

    def _ensure_user_data_file(self):
        """确保用户数据文件存在"""
        if not os.path.exists(self._USER_DATA_FILE):
            initial_data = {
                "users": [
                    {
                        "username": "root",
                        "password": "150972",
                        "email": "root@example.com",
                        "role": "admin",
                        "created_at": datetime.now().isoformat()
                    },
                    {
                        "username": "admin",
                        "password": "admin123",
                        "email": "admin@example.com",
                        "role": "user",
                        "created_at": datetime.now().isoformat()
                    }
                ]
            }
            self.write_user_data(initial_data)
            print(f"已创建初始用户数据文件: {self._USER_DATA_FILE}")

    def read_user_data(self):
        """读取用户数据"""
        with open(self._USER_DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

    def write_user_data(self, data):
        """写入用户数据"""
        with open(self._USER_DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _is_date_column(self, col):
        """判断列名是否为日期格式"""
        if isinstance(col, (datetime,)):
            return True
        if isinstance(col, str):
            return bool(re.match(r'^\d{4}-\d{2}-\d{2}', col))
        return False

    def read_schedule_data(self, year, month, force_refresh=False):
        """读取指定月份的班表数据，带缓存"""
        import pandas as pd
        import numpy as np

        current_time = time.time()
        sheet_name = f"{year}年{month}月班表"

        # 构建缓存键
        cache_key = f"{year}_{month}"
        
        if not force_refresh and self._schedule_cache is not None and \
           self._schedule_cache.get('key') == cache_key and \
           (current_time - self._schedule_cache_time) < self._CACHE_DURATION:
            return self._schedule_cache

        try:
            print(f"读取班表文件: {self._SCHEDULE_FILE}")
            excel_file = pd.ExcelFile(self._SCHEDULE_FILE)
            
            # 检查 sheet 是否存在
            if sheet_name not in excel_file.sheet_names:
                print(f"警告: Sheet '{sheet_name}' 不存在，尝试读取第一个可用的 sheet")
                sheet_name = excel_file.sheet_names[0] if excel_file.sheet_names else None
                if not sheet_name:
                    return None
            
            df = pd.read_excel(self._SCHEDULE_FILE, sheet_name=sheet_name)
            df = df.dropna(subset=['姓名'])

            schedule_dict = {}
            date_columns = [col for col in df.columns if self._is_date_column(col)]

            for _, row in df.iterrows():
                employee_name = row['姓名']
                if pd.notna(employee_name):
                    for date_col in date_columns:
                        date_str = str(date_col)[:10]
                        shift_value = row[date_col]
                        if pd.notna(shift_value):
                            shift = str(shift_value).strip()
                            if shift and shift != 'nan':
                                schedule_dict[f"{employee_name}_{date_str}"] = shift

            employees_data = df.to_dict('records')
            employees_clean = self._clean_data(employees_data)

            self._schedule_cache = {
                'key': cache_key,
                'employees': employees_clean,
                'schedule': schedule_dict,
                'date_columns': [str(d)[:10] for d in date_columns]
            }
            self._schedule_cache_time = current_time
            return self._schedule_cache

        except Exception as e:
            print(f"加载班表数据错误: {e}")
            import traceback
            traceback.print_exc()
            return None

    def write_schedule_data(self, df, year, month):
        """写入指定月份的班表数据到Excel"""
        import pandas as pd

        sheet_name = f"{year}年{month}月班表"
        
        # 读取现有的所有 sheets
        excel_file = pd.ExcelFile(self._SCHEDULE_FILE)
        all_sheets = {}
        for name in excel_file.sheet_names:
            if name != sheet_name:
                all_sheets[name] = excel_file.parse(name)
        
        # 添加或更新当前月份的 sheet
        all_sheets[sheet_name] = df
        
        # 写入文件
        with pd.ExcelWriter(self._SCHEDULE_FILE, engine='openpyxl', mode='w') as writer:
            for name, sheet_df in all_sheets.items():
                sheet_df.to_excel(writer, sheet_name=name, index=False)
        
        self._schedule_cache = None
        self._schedule_cache_time = 0

    def invalidate_schedule_cache(self):
        """使班表缓存失效"""
        self._schedule_cache = None
        self._schedule_cache_time = 0

    def _clean_data(self, obj):
        """递归清理数据，处理 Timestamp、NaT 和 NaN"""
        import pandas as pd
        import numpy as np

        if obj is None:
            return None
        if isinstance(obj, (dict, list)):
            return self._clean_dict_list(obj)
        if hasattr(obj, '__class__') and obj.__class__.__name__ == 'NaTType':
            return None
        try:
            if pd.isna(obj):
                return ""
        except (ValueError, TypeError):
            pass
        if hasattr(obj, 'strftime'):
            return obj.strftime('%Y-%m-%d')
        if isinstance(obj, (int, float, bool, str)):
            return obj if obj is not None else ""
        return str(obj) if obj is not None else ""

    def _clean_dict_list(self, obj):
        """清理字典或列表"""
        import pandas as pd
        import numpy as np

        if isinstance(obj, dict):
            result = {}
            for k, v in obj.items():
                if hasattr(k, 'strftime'):
                    k = k.strftime('%Y-%m-%d')
                result[k] = self._clean_data(v)
            return result
        elif isinstance(obj, list):
            return [self._clean_data(item) for item in obj]
        return obj

    def get_clean_value(self, value):
        """获取干净的单个值"""
        return self._clean_data(value)

    @property
    def user_data_file(self):
        """获取用户数据文件路径"""
        return self._USER_DATA_FILE

    @property
    def schedule_file(self):
        """获取班表文件路径"""
        return self._SCHEDULE_FILE

    @property
    def data_dir(self):
        """获取数据目录路径"""
        return self._DATA_DIR

    def export_schedule_to_xlsx(self, year, month, output_path=None):
        """导出班表到指定路径"""
        import pandas as pd
        import shutil

        if output_path is None:
            output_path = self._SCHEDULE_FILE

        # 复制文件到指定位置
        shutil.copy2(self._SCHEDULE_FILE, output_path)
        return output_path
