# 项目依赖说明

## Python依赖
项目需要以下Python库：
- pandas
- openpyxl
- numpy

安装方法：
```bash
pip install -r requirements.txt
```

## 前端资源
### 需本地化的外部资源

1. **echarts.min.js** - 图表库
   - 原地址：https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js
   - 目标位置：resource/echarts.min.js
   - 下载方法：
     ```
     curl -o resource/echarts.min.js https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js
     ```

2. **已有本地资源**（无需下载）：
   - resource/tailwind.min.js
   - resource/fonts/font-awesome.min.css 及相关字体文件
   - resource/MainBG.png

## 服务器配置
修改 `config.json` 文件来配置服务器地址和端口。
