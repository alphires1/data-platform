#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据平台 - 核心架构组件

提供 Handler 观察者接口和数据存储管理
"""

from abc import ABC, abstractmethod
import json
import urllib.parse
from http import HTTPStatus
from datetime import datetime
from data_tools import DataTools


class BaseObserver(ABC):
    """观察者接口基类 - 所有业务模块都需要实现这个接口

    该基类已实现单例模式，所有子类自动继承单例特性
    """

    _instances = {}

    def __new__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__new__(cls, *args, **kwargs)
        return cls._instances[cls]

    def __init__(self):
        self._data_tools = DataTools()
        self._event_types = []

    @abstractmethod
    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断该观察者是否能处理当前事件"""
        pass

    @abstractmethod
    def update(self, event):
        """观察者回调方法 - 接收事件通知并处理"""
        pass

    def send_json_response(self, request_handler, data, status=HTTPStatus.OK):
        """发送 JSON 响应"""
        request_handler.send_response(status)
        request_handler.send_header('Content-Type', 'application/json')
        request_handler.send_header('Access-Control-Allow-Origin', '*')
        request_handler.end_headers()
        request_handler.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    @property
    def event_types(self):
        """获取该观察者感兴趣的事件类型"""
        return self._event_types


class ScheduleObserver(BaseObserver):
    """班表观察者 - 处理班表相关事件"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断是否可以处理当前事件"""
        return path == '/api/schedule' and method in ['GET']

    def update(self, event):
        """观察者回调方法 - 处理班表请求"""
        username = self._get_username_from_query(event.request_handler)
        year = self._get_year_from_query(event.request_handler)
        month = self._get_month_from_query(event.request_handler)
        self._handle_get_schedule(event.request_handler, username, year, month)

    def _get_username_from_query(self, request_handler):
        """从查询参数获取用户名"""
        parsed = urllib.parse.urlparse(request_handler.path)
        query_params = urllib.parse.parse_qs(parsed.query)
        username_list = query_params.get('username', [''])
        return username_list[0] if username_list else ''

    def _get_year_from_query(self, request_handler):
        parsed = urllib.parse.urlparse(request_handler.path)
        query_params = urllib.parse.parse_qs(parsed.query)
        year_list = query_params.get('year', [''])
        return int(year_list[0]) if year_list and year_list[0] else datetime.now().year

    def _get_month_from_query(self, request_handler):
        parsed = urllib.parse.urlparse(request_handler.path)
        query_params = urllib.parse.parse_qs(parsed.query)
        month_list = query_params.get('month', [''])
        return int(month_list[0]) if month_list and month_list[0] else datetime.now().month

    def _load_schedule_data(self, year, month):
        """加载指定月份的班表数据 - 委托给 DataTools"""
        return self._data_tools.read_schedule_data(year, month)

    def _handle_get_schedule(self, request_handler, username, year, month):
        """处理获取班表请求"""
        try:
            data = self._load_schedule_data(year, month)

            if data is None:
                self.send_json_response(request_handler, {
                    "success": False,
                    "message": "无法加载班表数据"
                }, HTTPStatus.INTERNAL_SERVER_ERROR)
                return

            employee = None
            for emp in data['employees']:
                if emp.get('姓名') == username:
                    employee = emp
                    break

            if employee is None:
                self.send_json_response(request_handler, {
                    "success": False,
                    "message": "未找到该员工的班表信息"
                }, HTTPStatus.NOT_FOUND)
                return

            user_schedule = {}
            for date_str in data['date_columns']:
                key = f"{username}_{date_str}"
                if key in data['schedule']:
                    user_schedule[date_str] = data['schedule'][key]

            schedule_info = {
                "success": True,
                "data": {
                    "姓名": self._data_tools.get_clean_value(employee.get('姓名')),
                    "对应管理": self._data_tools.get_clean_value(employee.get('对应管理')),
                    "当日目标量": self._data_tools.get_clean_value(employee.get('当日目标量')),
                    "当日出勤状态": self._data_tools.get_clean_value(employee.get('当日出勤状态')),
                    "当月已休": self._data_tools.get_clean_value(employee.get('当月已休')),
                    "当月余休": self._data_tools.get_clean_value(employee.get('当月余休')),
                    "性质": self._data_tools.get_clean_value(employee.get('性质')),
                    "模式": self._data_tools.get_clean_value(employee.get('模式')),
                    "入职日期": self._data_tools.get_clean_value(employee.get('入职日期')),
                    "工号": self._data_tools.get_clean_value(employee.get('工号')),
                    "司龄段": self._data_tools.get_clean_value(employee.get('司龄段')),
                    "司龄段目标": self._data_tools.get_clean_value(employee.get('司龄段目标')),
                    "在职状态": self._data_tools.get_clean_value(employee.get('在职状态')),
                    "schedule": user_schedule
                }
            }

            self.send_json_response(request_handler, schedule_info)

        except Exception as e:
            print(f"获取班表错误: {e}")
            self.send_json_response(request_handler, {
                "success": False,
                "message": str(e)
            }, HTTPStatus.INTERNAL_SERVER_ERROR)


class ScheduleAdminObserver(BaseObserver):
    """管理员班表观察者 - 处理管理员班表管理相关事件"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断是否可以处理当前事件"""
        return path == '/api/schedule/admin' and method == 'GET'

    def update(self, event):
        """观察者回调方法 - 处理管理员获取班表请求"""
        username = self._get_username_from_query(event.request_handler)
        year = self._get_year_from_query(event.request_handler)
        month = self._get_month_from_query(event.request_handler)
        self._handle_get_admin_schedule(event.request_handler, username, year, month)

    def _get_username_from_query(self, request_handler):
        parsed = urllib.parse.urlparse(request_handler.path)
        query_params = urllib.parse.parse_qs(parsed.query)
        username_list = query_params.get('username', [''])
        return username_list[0] if username_list else ''

    def _get_year_from_query(self, request_handler):
        parsed = urllib.parse.urlparse(request_handler.path)
        query_params = urllib.parse.parse_qs(parsed.query)
        year_list = query_params.get('year', [''])
        return int(year_list[0]) if year_list and year_list[0] else datetime.now().year

    def _get_month_from_query(self, request_handler):
        parsed = urllib.parse.urlparse(request_handler.path)
        query_params = urllib.parse.parse_qs(parsed.query)
        month_list = query_params.get('month', [''])
        return int(month_list[0]) if month_list and month_list[0] else datetime.now().month + 1

    def _handle_get_admin_schedule(self, request_handler, admin_username, year, month):
        """处理管理员获取管辖员工班表请求"""
        try:
            data = self._load_schedule_data(year, month)

            if data is None:
                self.send_json_response(request_handler, {
                    "success": False,
                    "message": "无法加载班表数据"
                }, HTTPStatus.INTERNAL_SERVER_ERROR)
                return

            employees = []
            for emp in data['employees']:
                if emp.get('对应管理') == admin_username:
                    employees.append(emp)

            if not employees:
                self.send_json_response(request_handler, {
                    "success": True,
                    "data": {
                        "employees": [],
                        "schedules": {},
                        "admin": admin_username
                    }
                })
                return

            admin_schedules = {}
            for date_str in data['date_columns']:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                if date_obj.year == year and date_obj.month == month:
                    for emp in employees:
                        emp_name = emp.get('姓名')
                        key = f"{emp_name}_{date_str}"
                        if key in data['schedule']:
                            admin_schedules[key] = data['schedule'][key]

            self.send_json_response(request_handler, {
                "success": True,
                "data": {
                    "employees": list(employees),
                    "schedules": admin_schedules,
                    "admin": admin_username
                }
            })

        except Exception as e:
            print(f"获取管理员班表错误: {e}")
            self.send_json_response(request_handler, {
                "success": False,
                "message": str(e)
            }, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _load_schedule_data(self, year, month):
        """加载指定月份的班表数据 - 委托给 DataTools"""
        return self._data_tools.read_schedule_data(year, month)


class ScheduleUpdateObserver(BaseObserver):
    """班表更新观察者 - 处理班表更新请求"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断是否可以处理当前事件"""
        return path == '/api/schedule/update' and method == 'POST'

    def update(self, event):
        """观察者回调方法 - 处理班表更新请求"""
        content_length = int(event.request_handler.headers.get('Content-Length', 0))
        post_data = event.request_handler.rfile.read(content_length).decode('utf-8')
        import json
        data = json.loads(post_data)
        self._handle_update_schedule(event.request_handler, data)

    def _handle_update_schedule(self, request_handler, data):
        """处理班表更新请求"""
        try:
            import pandas as pd
            username = data.get('username')
            changes = data.get('changes', {})
            year = data.get('year', datetime.now().year)
            month = data.get('month', datetime.now().month)

            if not username or not changes:
                self.send_json_response(request_handler, {
                    "success": False,
                    "message": "缺少必要参数"
                }, HTTPStatus.BAD_REQUEST)
                return

            sheet_name = f"{year}年{month}月班表"
            df = pd.read_excel(self._data_tools.schedule_file, sheet_name=sheet_name)
            df = df.dropna(subset=['姓名'])

            date_columns = [col for col in df.columns if self._data_tools._is_date_column(col)]

            updated_count = 0
            for key, new_shift in changes.items():
                parts = key.rsplit('_', 1)
                if len(parts) == 2:
                    emp_name, date_str = parts
                    try:
                        for date_col in date_columns:
                            col_str = str(date_col)[:10]
                            if col_str == date_str:
                                mask = df['姓名'] == emp_name
                                if mask.any():
                                    df.loc[mask, date_col] = new_shift
                                    updated_count += 1
                                break
                    except ValueError:
                        continue

            if updated_count > 0:
                self._data_tools.write_schedule_data(df, year, month)

            self.send_json_response(request_handler, {
                "success": True,
                "message": f"成功更新 {updated_count} 条记录"
            })

        except Exception as e:
            print(f"更新班表错误: {e}")
            import traceback
            traceback.print_exc()
            self.send_json_response(request_handler, {
                "success": False,
                "message": str(e)
            }, HTTPStatus.INTERNAL_SERVER_ERROR)


class ScheduleExportObserver(BaseObserver):
    """班表导出观察者 - 处理班表导出请求"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断是否可以处理当前事件"""
        return path == '/api/schedule/export' and method == 'GET'

    def update(self, event):
        """观察者回调方法 - 处理班表导出请求"""
        import urllib.parse
        parsed_path = urllib.parse.urlparse(event.request_handler.path)
        query_params = urllib.parse.parse_qs(parsed_path.query)
        
        year = int(query_params.get('year', [datetime.now().year])[0])
        month = int(query_params.get('month', [datetime.now().month])[0])
        
        self._handle_export(event.request_handler, year, month)

    def _handle_export(self, request_handler, year, month):
        """处理班表导出请求"""
        try:
            import os
            import tempfile
            
            # 创建临时文件
            temp_dir = tempfile.mkdtemp()
            temp_file = os.path.join(temp_dir, f'班表_{year}年{month}月.xlsx')
            
            # 导出班表
            self._data_tools.export_schedule_to_xlsx(year, month, temp_file)
            
            # 读取文件内容
            with open(temp_file, 'rb') as f:
                file_content = f.read()
            
            # 清理临时文件
            try:
                import shutil
                shutil.rmtree(temp_dir)
            except:
                pass
            
            # 发送文件
            request_handler.send_response(HTTPStatus.OK)
            request_handler.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            request_handler.send_header('Content-Disposition', f'attachment; filename=班表_{year}年{month}月.xlsx')
            request_handler.send_header('Content-Length', str(len(file_content)))
            request_handler.send_header('Access-Control-Allow-Origin', '*')
            request_handler.end_headers()
            request_handler.wfile.write(file_content)
            
        except Exception as e:
            print(f"导出班表错误: {e}")
            import traceback
            traceback.print_exc()
            self.send_json_response(request_handler, {
                "success": False,
                "message": str(e)
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
