# Proxy Manager

一个用于存储 VLESS 节点、编排 Mihomo 多跳链路并生成 Clash Meta/Mihomo 订阅的轻量控制面。

当前 MVP 支持：

- 导入并存储 `vless://`、`hysteria2://` 节点链接；
- 使用 `node_type + config(JSON)` 存储协议无关的节点目录；
- 通过节点处理器策略解析 URI 并生成对应的 Mihomo 节点配置；
- 节点去重、启用/禁用和删除保护；
- 按“入口 → 中继 → 出口”顺序编排节点；
- 使用 Mihomo `dialer-proxy` 生成真实多跳 YAML；
- 通过 Token URL 提供订阅；
- React Web UI + FastAPI API；
- Docker Compose 一键部署。

## Docker 部署

需要已安装 Docker 和 Docker Compose：

```bash
docker compose up --build -d
```

默认访问 `http://localhost`。SQLite 数据库持久化在项目根目录的 `data/`。

自定义端口或公共订阅地址：

```bash
PORT=8080 PUBLIC_BASE_URL=https://proxy.example.com docker compose up --build -d
```

## 本地开发

后端：

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

前端：

```bash
cd frontend
npm install
npm run dev
```

访问 `http://localhost:5173`，Vite 会将 `/api` 和 `/subscriptions` 代理到后端。

## 测试

```bash
cd backend
pytest
```

前端类型检查和构建：

```bash
cd frontend
npm run typecheck
npm run build
```

## 链路说明

生成的 YAML 面向 Clash Meta/Mihomo，不保证旧版 Clash 兼容。编排顺序为：

```text
客户端 -> 入口 -> 中继 -> 出口 -> 目标站点
```

每个后续节点使用 `dialer-proxy` 指向前一跳，最终策略组选择出口节点别名。
