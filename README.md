# Market Agent v2.0

A股量化选股智能体 - 支持反馈学习与策略进化的智能选股系统

## 功能特性

### 核心功能
- **四维度选股**: 技术面 + 基本面 + 舆情面 + 供需面
- **反馈学习**: 基于持仓验证的正/负反馈机制，自动优化权重
- **RAG知识库**: ChromaDB + Sentence Transformers 智能检索历史经验
- **策略进化**: 权重自动调整，发现最优配置

### 分析模块
- **技术分析**: 均线、MACD、KDJ、RSI、布林带等指标
- **基本面分析**: 估值模型、财务指标筛选
- **舆情分析**: 雪球/淘股吧爬虫、热点检测、情绪分析
- **供需分析**: 流通股、股东数、换手率等稀缺性指标

### Web界面 (Streamlit)
- **仪表板**: 市场概览、热门股票
- **执行计划**: 一键执行选股、查看历史
- **持仓追踪**: 价格更新、收益验证、手动平仓
- **反馈学习**: 查看反馈记录、胜率统计
- **权重管理**: 滑动调整、权重历史
- **知识库**: RAG智能检索、案例查看

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

### 方式一: 命令行运行

```bash
export MARKET_AGENT_ROOT=/mnt/e/project/open_project/market_agent
python main.py
```

### 方式二: Web界面

```bash
bash start_web.sh
```

访问 http://localhost:8501

### 方式三: API服务

```bash
python api/server.py
```

## 配置

编辑 `.env` 文件:

```env
TUSHARE_TOKEN=your_token
TRACKED_STOCKS=600000,600519,000001,000858,300750,601318,600036,000333
DINGTALK_WEBHOOK=
```

## 权重配置

| 维度 | 默认权重 | 说明 |
|------|---------|------|
| 技术面 | 0.15 | 趋势、MACD、KDJ、成交量 |
| 基本面 | 0.30 | PE/PB、ROE、净利润增速 |
| 舆情面 | 0.30 | 讨论热度、情绪分析 |
| 供需面 | 0.25 | 流通股、换手率 |

## 反馈学习机制

### 验证周期
- **1-3个月**: 持仓验证时间窗口

### 正反馈 (+奖励)
| 收益 | 得分 |
|------|------|
| > +50% | +50 |
| > +20% | +20 |
| > +10% | +10 |

### 负反馈 (-惩罚)
| 收益 | 得分 |
|------|------|
| < -20% | -20 |
| < -10% | -10 |

### 阈值
- 反馈阈值: ±10%
- 止损线: -10%
- 止盈线: +20%

## 目录结构

```
market_agent/
├── api/                  # API服务
├── app.py               # Web界面 (Streamlit)
├── config/              # 配置 (settings.py, strategies.yaml)
├── data/                # 数据层
│   ├── fetcher/         # 数据获取
│   └── storage/         # SQLite存储
├── analysis/            # 分析引擎
│   ├── technical/      # 技术分析
│   ├── fundamental/     # 基本面
│   ├── social/         # 舆情
│   └── supply_demand/   # 供需
├── strategy/            # 选股引擎
├── signal/              # 信号风控
├── backtest/            # 回测
├── report/              # 报告生成
├── scheduler/           # 任务调度
├── learning/           # ⭐ 学习与进化模块
│   ├── execution_logger.py   # 执行计划记录
│   ├── price_tracker.py      # 价格追踪验证
│   ├── feedback_engine.py  # 反馈学习引擎
│   ├── weight_optimizer.py # 权重优化
│   └── rag_system.py      # RAG知识库
├── monitor/            # 监控
├── utils/              # 工具
├── main.py             # 主入口
└── requirements.txt   # 依赖
```

## 数据库表

| 表名 | 用途 |
|------|------|
| `selection_records` | 选股记录 |
| `execution_logs` | 执行计划日志 |
| `price_tracking` | 持仓价格追踪 |
| `feedback_records` | 反馈学习记录 |
| `model_weights` | 权重版本历史 |
| `knowledge_base` | RAG知识库 |

## API接口

```
GET  /api/v1/quote/{code}        # 实时行情
GET  /api/v1/kline/{code}        # K线数据
GET  /api/v1/indicator/{code}    # 技术指标
GET  /api/v1/selection/daily     # 每日选股
POST /api/v1/selection/run      # 运行选股
GET  /api/v1/supply_demand/{code} # 供需分析
```

## 定时任务

| 时间 | 任务 |
|------|------|
| 9:30 | 实时行情更新 |
| 15:00 | 日K线数据更新 |
| 21:00 | 选股生成 |
| 21:30 | 报告生成 |

## 技术栈

- **Python 3.10+**
- **数据处理**: pandas, numpy
- **行情数据**: akshare (东方财富API)
- **财务数据**: tushare
- **存储**: SQLite, ChromaDB
- **Web**: Streamlit, FastAPI
- **调度**: APScheduler
- **RAG**: ChromaDB, Sentence Transformers

## 使用流程

### 1. 执行选股
1. 打开 Web界面 → 执行计划
2. 点击「一键执行选股」

### 2. 追踪持仓
1. 执行计划 → 历史记录查看
2. 持仓追踪 → 更新价格

### 3. 验证收益
1. 持仓追踪 → 选择验证周期
2. 点击「验证收益」生成反馈

### 4. 优化权重
1. 反馈学习 → 查看胜率
2. 点击「立即优化权重」

### 5. 知识检索
1. 知识库 → 输入问题
2. 获取历史相似案例

## 注意事项

- 数据API需要网络连接中国境内服务器
- WSL环境需配置 `/etc/resolv.conf` DNS
- ChromaDB/sentence-transformers 为可选依赖
- USE_MOCK_DATA=True 时使用模拟数据