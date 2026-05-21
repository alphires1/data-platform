#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据平台后端服务器

基于观察者模式重构，实现事件发布/订阅机制
"""

import http.server
import json
import os
import time
import urllib.parse
from http import HTTPStatus
from datetime import datetime

from handlers import BaseObserver, ScheduleObserver, ScheduleAdminObserver, ScheduleUpdateObserver, ScheduleExportObserver
from data_tools import DataTools
from router import EventPublisher
from config import config


class ServerConfig:
    """服务器配置类"""
    
    def __init__(self, host=None, port=None):
        self._host = host or config.host
        self._port = port or config.port

    @property
    def host(self):
        return self._host

    @host.setter
    def host(self, value):
        self._host = value

    @property
    def port(self):
        return self._port

    @port.setter
    def port(self, value):
        if isinstance(value, int) and 1 <= value <= 65535:
            self._port = value
        else:
            raise ValueError("端口号必须在1-65535之间")

    @property
    def server_address(self):
        return (self._host, self._port)

    @property
    def base_url(self):
        return f"http://{self._host}:{self._port}"


class AuthObserver(BaseObserver):
    """认证观察者 - 处理用户登录、注册、用户列表事件"""

    def __init__(self):
        super().__init__()
        self._event_types = ['GET', 'POST']  # 感兴趣的事件类型

    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断是否可以处理当前事件"""
        return path in ['/api/login', '/api/register', '/api/users']

    def update(self, event):
        """观察者回调方法 - 处理事件"""
        path = event.path
        method = event.method
        request_handler = event.request_handler

        if path == '/api/users' and method == 'GET':
            self._handle_get_users(request_handler)
        elif path == '/api/register' and method == 'POST':
            self._handle_register(request_handler)
        elif path == '/api/login' and method == 'POST':
            self._handle_login(request_handler)

    def _handle_get_users(self, request_handler):
        """处理获取用户列表请求"""
        try:
            data = self._data_tools.read_user_data()
            self.send_json_response(request_handler, {
                "success": True,
                "users": data["users"]
            })
        except Exception as e:
            print(f"获取用户列表错误: {e}")
            request_handler.send_error(HTTPStatus.INTERNAL_SERVER_ERROR)

    def _handle_register(self, request_handler):
        """处理用户注册请求"""
        try:
            content_length = int(request_handler.headers['Content-Length'])
            body = request_handler.rfile.read(content_length).decode('utf-8')
            user_data = json.loads(body)

            if 'username' not in user_data or 'password' not in user_data:
                request_handler.send_error(HTTPStatus.BAD_REQUEST)
                return

            data = self._data_tools.read_user_data()

            username_exists = any(user['username'] == user_data['username'] for user in data['users'])

            if username_exists:
                self.send_json_response(request_handler, {
                    "success": False,
                    "message": "用户名已存在"
                }, HTTPStatus.CONFLICT)
                return

            new_user = {
                "username": user_data['username'],
                "password": user_data['password'],
                "email": user_data.get('email', ''),
                "role": "user",
                "created_at": datetime.now().isoformat()
            }

            data['users'].append(new_user)
            self._data_tools.write_user_data(data)

            self.send_json_response(request_handler, {
                "success": True,
                "message": "注册成功"
            })

        except json.JSONDecodeError:
            request_handler.send_error(HTTPStatus.BAD_REQUEST)
        except Exception as e:
            print(f"注册错误: {e}")
            request_handler.send_error(HTTPStatus.INTERNAL_SERVER_ERROR)

    def _handle_login(self, request_handler):
        """处理用户登录请求"""
        try:
            content_length = int(request_handler.headers['Content-Length'])
            body = request_handler.rfile.read(content_length).decode('utf-8')
            credentials = json.loads(body)

            if 'username' not in credentials or 'password' not in credentials:
                request_handler.send_error(HTTPStatus.BAD_REQUEST)
                return

            data = self._data_tools.read_user_data()

            user = next(
                (user for user in data['users']
                 if user['username'] == credentials['username'] and
                 user['password'] == credentials['password']),
                None
            )

            if user:
                self.send_json_response(request_handler, {
                    "success": True,
                    "user": {
                        "username": user['username'],
                        "role": user['role']
                    }
                })
            else:
                self.send_json_response(request_handler, {
                    "success": False,
                    "message": "用户名或密码错误"
                }, HTTPStatus.UNAUTHORIZED)

        except json.JSONDecodeError:
            request_handler.send_error(HTTPStatus.BAD_REQUEST)
        except Exception as e:
            print(f"登录错误: {e}")
            request_handler.send_error(HTTPStatus.INTERNAL_SERVER_ERROR)


class StaticFileObserver(BaseObserver):
    """静态文件观察者 - 处理静态文件请求事件"""

    def __init__(self):
        super().__init__()
        self._event_types = ['GET']  # 只对GET请求感兴趣
        self._base_dir = os.path.dirname(os.path.abspath(__file__))
        self._content_types = {
            '.html': 'text/html; charset=utf-8',
            '.js': 'text/javascript; charset=utf-8',
            '.css': 'text/css; charset=utf-8',
            '.json': 'application/json; charset=utf-8',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
        }

    def can_handle(self, event_type: str, path: str, method: str) -> bool:
        """判断是否可以处理当前事件"""
        return method == 'GET' and not path.startswith('/api')

    def update(self, event):
        """观察者回调方法 - 处理静态文件请求事件"""
        path = event.path
        request_handler = event.request_handler

        if path == '/':
            path = '/index.html'

        file_path = os.path.join(self._base_dir, path[1:])

        if not os.path.exists(file_path):
            request_handler.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        try:
            content_type = self._get_content_type(file_path)

            with open(file_path, 'rb') as f:
                content = f.read()

            request_handler.send_response(HTTPStatus.OK)
            request_handler.send_header('Content-Type', content_type)
            request_handler.send_header('Content-Length', str(len(content)))
            request_handler.send_header('Access-Control-Allow-Origin', '*')
            request_handler.end_headers()
            request_handler.wfile.write(content)

        except Exception as e:
            print(f"读取文件错误: {e}")
            request_handler.send_error(HTTPStatus.INTERNAL_SERVER_ERROR)

    def _get_content_type(self, file_path):
        """根据文件扩展名返回适当的Content-Type"""
        ext = os.path.splitext(file_path)[1].lower()
        return self._content_types.get(ext, 'application/octet-stream')


class DataPlatformHTTPHandler(http.server.BaseHTTPRequestHandler):
    """数据平台HTTP请求处理器"""

    def __init__(self, *args, **kwargs):
        self._publisher = EventPublisher()
        self._register_observers()
        super().__init__(*args, **kwargs)

    def _register_observers(self):
        """注册所有观察者"""
        self._publisher.register_observer(AuthObserver())
        self._publisher.register_observer(StaticFileObserver())
        self._publisher.register_observer(ScheduleObserver())
        self._publisher.register_observer(ScheduleAdminObserver())
        self._publisher.register_observer(ScheduleUpdateObserver())
        self._publisher.register_observer(ScheduleExportObserver())

    def do_OPTIONS(self):
        """处理OPTIONS请求，用于CORS预检"""
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        """处理GET请求 - 发布GET事件"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if not self._publisher.publish_event(self, path, 'GET'):
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        """处理POST请求 - 发布POST事件"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if not self._publisher.publish_event(self, path, 'POST'):
            self.send_error(HTTPStatus.NOT_FOUND)

    def log_message(self, format, *args):
        """自定义日志格式"""
        now = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
        print(f"[{now}] {self.client_address[0]} - {format % args}")


class DataPlatformServer:
    """数据平台服务器主类"""

    _instance = None

    def __new__(cls, config=None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._config = config or ServerConfig()
            cls._instance._http_server = None
        return cls._instance

    @property
    def config(self):
        return self._config

    @property
    def is_running(self):
        return self._http_server is not None

    def start(self):
        """启动服务器"""
        if self.is_running:
            print("服务器已经在运行中")
            return

        try:
            self._http_server = http.server.HTTPServer(
                self._config.server_address,
                DataPlatformHTTPHandler
            )

            print(f"数据平台服务器启动在 {self._config.base_url}")
            print(f"数据文件路径: {DataTools().user_data_file}")
            print("按 Ctrl+C 停止服务器")

            self._http_server.serve_forever()
        except KeyboardInterrupt:
            self.stop()
        except Exception as e:
            print(f"服务器启动失败: {e}")
            self._http_server = None

    def stop(self):
        """停止服务器"""
        if self._http_server:
            print("\n服务器正在关闭...")
            self._http_server.server_close()
            self._http_server = None
            print("服务器已关闭")
        else:
            print("服务器未在运行")


def main():
    """主入口函数"""
    server = DataPlatformServer()
    server.start()


if __name__ == '__main__':
    main()