# Smart Customer Support & Task Dispatcher (Multi-Agent)

一个可直接运行的多 Agent 客服分派系统，覆盖：

- 自动理解用户问题
- 问题类型判断（分类 Agent）
- 分派给合适子 Agent/团队成员（路由 Agent）
- 工单状态追踪（追踪 Agent）
- 自动总结反馈（总结 Agent）
- 复杂度评分、SLA 截止时间与自动超时升级
- 技能+负载的候选执行人排序
- 工单状态机合法流转校验

## 1. 安装依赖

```bash
pip install -r requirements.txt
```

## 2. 启动服务

```bash
uvicorn app.main:app --reload --port 8000
```

## 3. 打开接口文档

- Swagger UI: http://127.0.0.1:8000/docs

## 4. 演示流程

### 4.1 创建工单（自动分类 + 分派）

```bash
curl -X POST "http://127.0.0.1:8000/tickets" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "C1001",
    "customer_name": "Alice",
    "message": "你们重复扣费了，我要退款，麻烦尽快处理",
    "channel": "app",
    "priority_hint": "urgent"
  }'
```

### 4.2 更新状态（处理中）

```bash
curl -X PATCH "http://127.0.0.1:8000/tickets/T-XXXXXXX/status" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "in_progress",
    "note": "已核验支付流水，开始退款流程",
    "resolver": "Billing-Agent"
  }'
```

### 4.3 查询工单（状态轨迹 + 自动总结）

```bash
curl "http://127.0.0.1:8000/tickets/T-XXXXXXX"
```

### 4.4 SLA 超时巡检（自动升级）

```bash
curl -X POST "http://127.0.0.1:8000/ops/sla-scan"
```

## 5. 系统架构

- `Coordinator Agent`：统一编排
- `Classifier Agent`：关键词 + 规则进行问题类型识别
- `Routing Agent`：根据类型/优先级/置信度决定分派对象
- `Tracker Agent`：维护状态流转历史
- `Summarizer Agent`：生成客户反馈与内部复盘摘要

## 6. 目录结构

```text
app/
  main.py                  # FastAPI API 入口
  agents/decision_engine.py# 分类/分派策略（长链决策逻辑）
  models/schemas.py        # 数据模型
  services/store.py        # 工单存储与状态追踪
  services/summarizer.py   # 自动摘要
requirements.txt
README.md
```

## 7. 可扩展方向

- 对接真实 LLM（OpenAI/私有模型）替换规则分类
- 对接消息队列（Kafka/RabbitMQ）做异步分派
- 增加 SLA 计时器和超时自动升级
- 接入企业 IM（飞书/钉钉/Slack）自动派单
- 落库到 MySQL/PostgreSQL 替代内存存储
