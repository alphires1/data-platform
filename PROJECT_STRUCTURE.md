# 数据平台项目结构

## 优化后的目录结构

```
data-platform/
├── config.json              # 全局服务器配置
├── config.py                # Python配置管理模块
├── server.py                # 主服务器文件
├── handlers.py              # 请求处理模块
├── router.py                # 路由/事件发布模块
├── data_tools.py            # 数据工具模块
├── download_resources.py    # 外部资源下载脚本
│
├── html/                    # HTML文件目录（待迁移）
├── css/                     # CSS文件目录（待迁移）
├── js/                      # JavaScript文件目录
│   └── config.js            # 前端配置文件
│
├── resource/                # 静态资源目录
│   ├── tailwind.min.js
│   ├── MainBG.png
│   ├── fonts/
│   │   └── font-awesome.min.css
│   └── echarts.min.js       # 需要下载
│
├── dependencies/            # 依赖管理目录
│   ├── requirements.txt
│   └── README.md
│
├── data/                    # 数据目录
│   ├── user_data.json
│   └── 班表.xlsx
│
├── index.html               # 登录页面
├── register.html            # 注册页面
├── dashboard.html           # 主仪表板
├── schedule.html            # 员工班表查看
└── schedule_admin.html      # 管理员班表管理
```

## 配置说明

### 后端配置 (config.json)
```json
{
  "server": {
    "host": "192.168.200.1",
    "port": 15097
  }
}
```

### 前端配置 (js/config.js)
```javascript
window.AppConfig = {
    server: {
        host: '192.168.200.1',
        port: 15097
    }
};
```

## 部署步骤

1. **下载外部资源**：
   ```bash
   python download_resources.py
   ```

2. **安装Python依赖**：
   ```bash
   pip install -r dependencies/requirements.txt
   ```

3. **配置服务器地址**：
   - 修改 `config.json`
   - 修改 `js/config.js`

4. **启动服务器**：
   ```bash
   python server.py
   ```

## 迁移待办

- [ ] 将HTML文件移动到 html/ 目录
- [ ] 将CSS样式分离到 css/ 目录
- [ ] 更新所有文件引用路径
