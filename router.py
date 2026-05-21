#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据平台 - 事件发布者（路由调度器）

提供事件发布/订阅机制，负责将HTTP请求作为事件广播给所有观察者
"""

from handlers import BaseObserver


class RequestEvent:
    """请求事件类 - 封装HTTP请求信息"""

    def __init__(self, request_handler, path, method):
        self._request_handler = request_handler
        self._path = path
        self._method = method
        self._handled = False

    @property
    def request_handler(self):
        return self._request_handler

    @property
    def path(self):
        return self._path

    @property
    def method(self):
        return self._method

    @property
    def handled(self):
        return self._handled

    @handled.setter
    def handled(self, value):
        self._handled = value


class EventPublisher:
    """事件发布者 - 负责管理观察者和事件广播"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._observers = []
        return cls._instance

    @property
    def observers(self):
        """获取所有已注册的观察者"""
        return self._observers.copy()

    def register_observer(self, observer: BaseObserver):
        """注册一个观察者"""
        if isinstance(observer, BaseObserver):
            if observer not in self._observers:
                self._observers.append(observer)
                print(f"观察者 {observer.__class__.__name__} 已注册")
        else:
            raise TypeError(f"observer 必须是 BaseObserver 的子类，当前类型: {type(observer)}")

    def unregister_observer(self, observer_class):
        """注销指定类型的观察者"""
        self._observers = [obs for obs in self._observers if not isinstance(obs, observer_class)]

    def clear_observers(self):
        """清空所有观察者"""
        self._observers.clear()

    def broadcast(self, event: RequestEvent) -> bool:
        """广播事件给所有观察者

        Args:
            event: 请求事件对象

        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        path_without_query = event.path.split('?')[0]
        for observer in self._observers:
            if observer.can_handle(event.method, path_without_query, event.method):
                try:
                    observer.update(event)
                    event.handled = True
                    return True
                except Exception as e:
                    print(f"观察者 {observer.__class__.__name__} 处理事件失败: {e}")
        return False

    def publish_event(self, request_handler, path: str, method: str) -> bool:
        """创建并发布请求事件"""
        event = RequestEvent(request_handler, path, method)
        return self.broadcast(event)

    def get_observer_count(self):
        """获取已注册观察者的数量"""
        return len(self._observers)