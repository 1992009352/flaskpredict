# 功率预测应用系统

## 项目简介

这是一个完整的能源管理系统，以功率预测为核心，支持多源气象数据接入、多算法融合预测、回测评估等功能。

## 核心功能

### 1. 数据采集
- **OpenWeatherMap API** - 全球气象数据
- **自定义 API** - 支持对接私有气象服务
- **文件导入** - CSV/Excel 批量导入
- **定时采集** - 每分钟自动采集

### 2. 预测算法
- **统计方法** - ARIMA、指数平滑
- **机器学习** - XGBoost、随机森林
- **深度学习** - LSTM、GRU
- **集成学习** - 投票、加权平均

### 3. 评估回测
- **评估指标** - MAE、RMSE、MAPE、R²
- **滚动回测** - 支持自定义训练/测试窗口
- **模型对比** - 多算法性能对比

### 4. 时间尺度
- **超短期** - 0-4小时，15分钟分辨率
- **短期** - 0-72小时，1小时分辨率
- **日前** - 1-7天，1小时分辨率
- **中期** - 1-4周，1天分辨率
- **长期** - 1-12月，1天分辨率

### 5. 两个细则
- 支持全国不同省份考核规则
- 可配置考核参数
- 帮助提升运营经济效益

## 技术架构

```
前端: HTML/CSS/JS + ECharts + Leaflet
后端: Flask + SQLAlchemy + JWT
数据库: PostgreSQL / SQLite (可选)
缓存: Redis (可选)
机器学习: scikit-learn + XGBoost + PyTorch
任务调度: APScheduler / Celery
```

## 快速开始

### 方式1: SQLite 版本（推荐新手）

无需安装数据库，直接运行：

```bash
# Windows
双击 start_simple.bat

# 或手动执行
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

### 方式2: PostgreSQL 版本（生产环境）

1. 安装 PostgreSQL
2. 创建数据库：
```sql
CREATE DATABASE energy_forecast;
```
3. 修改 `config.py` 中的数据库连接
4. 运行：
```bash
双击 start.bat
```

## API 文档

### 认证
```
POST /api/v1/auth/login     # 登录
GET  /api/v1/auth/profile   # 获取用户信息
POST /api/v1/auth/logout    # 登出
```

### 场站管理
```
GET    /api/v1/stations           # 场站列表
POST   /api/v1/stations           # 创建场站
GET    /api/v1/stations/:id       # 场站详情
PUT    /api/v1/stations/:id       # 更新场站
DELETE /api/v1/stations/:id       # 删除场站
```

### 数据管理
```
GET  /api/v1/data/weather/:station_id    # 气象数据
GET  /api/v1/data/power/:station_id      # 功率数据
POST /api/v1/data/import                  # 数据导入
GET  /api/v1/data/quality/:station_id    # 数据质量
```

### 预测
```
GET  /api/v1/prediction/models     # 模型列表
POST /api/v1/prediction/models     # 创建模型
POST /api/v1/prediction/train      # 训练模型
POST /api/v1/prediction/predict    # 执行预测
POST /api/v1/prediction/backtest   # 回测
```

### 告警
```
GET  /api/v1/alarms                  # 告警列表
PUT  /api/v1/alarms/:id/acknowledge  # 确认告警
GET  /api/v1/alarms/rules            # 告警规则
POST /api/v1/alarms/rules            # 创建规则
```

## 默认账号

- **管理员**: admin / admin123
- **普通用户**: user / user123

## 示例场站

系统预置了3个示例场站：

1. **青海共和光伏电站** - 100MW
2. **甘肃酒泉风电场** - 200MW
3. **新疆哈密光伏电站** - 150MW

## 数据源配置

### OpenWeatherMap
从 https://openweathermap.org/api 获取 API Key

### 自定义 API
已对接通用气象功率预测接口：
```
POST http://8.138.118.21:9090/api/v1/forecast
参数: longitude, latitude, start_date, end_date, type
```

## 目录结构

```
energy-forecast-system/
├── app/
│   ├── api/              # API 接口
│   ├── models/           # 数据模型
│   ├── collectors/       # 数据采集器
│   ├── prediction/       # 预测算法
│   └── services/        # 业务服务
├── config.py             # 配置文件
├── run.py                # 主入口
├── init_db.py            # 数据库初始化
├── requirements.txt      # 依赖列表
└── start.bat             # 启动脚本
```

## 下一步

1. 集成前端界面
2. 接入真实 SCADA 系统
3. 优化预测算法
4. 添加更多评估指标
5. 实现自动调参

## 联系方式

如有问题，请联系技术支持。

---

**版本**: v1.0.0  
**更新日期**: 2026-04-07
