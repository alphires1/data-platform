#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
下载必要的外部资源到本地
"""

import os
import urllib.request


def download_file(url, destination):
    """下载文件到指定位置"""
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    
    print(f'正在下载: {url}')
    print(f'保存到: {destination}')
    
    try:
        urllib.request.urlretrieve(url, destination)
        print('下载成功！')
        return True
    except Exception as e:
        print(f'下载失败: {e}')
        return False


def main():
    """主函数"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    resource_dir = os.path.join(base_dir, 'resource')
    
    resources = [
        {
            'url': 'https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js',
            'dest': os.path.join(resource_dir, 'echarts.min.js')
        }
    ]
    
    print('开始下载外部资源...\n')
    
    success_count = 0
    for res in resources:
        if download_file(res['url'], res['dest']):
            success_count += 1
        print()
    
    print(f'\n下载完成: {success_count}/{len(resources)} 个文件成功')


if __name__ == '__main__':
    main()
