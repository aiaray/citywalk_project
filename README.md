# CityWalk Route Planner

这是一个面向上海 CityWalk 的路线推荐项目，包含 Flask 后端、微信小程序前端和数据处理脚本。

## 目录结构

```text
citywalk_project/
  backend/      Flask API 服务和后端模块
  frontend/     微信小程序前端
  scripts/      数据集生成、POI 合并、POI 标签处理脚本
  data/         本地数据目录，默认不提交原始数据和生成数据
  docs/         项目整理说明
```

后端核心模块：

```text
backend/
  app.py                     应用入口
  citywalk_app/
    config.py                环境变量和配置
    routes.py                Flask 路由
    sessions.py              会话状态管理
    geo.py                   距离计算和 TSP 路径排序
    probability.py           用户画像概率工具
    logging_utils.py         接口日志格式化
    services/
      constraints.py         用户约束解析
      gaode.py               高德 POI 和步行路线调用
      route_planner.py       路线校验与调整
      llm.py                 LLM 调用和路线生成
      profile.py             用户画像结果计算
```

## 本地运行后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example ..\.env
python app.py
```

运行前需要在 `.env` 或系统环境变量中配置：

- `NVIDIA_API_KEY`
- `GAODE_API_KEY`

## 主要接口

- `GET /plan_route`：根据用户输入生成路线
- `POST /chat_route`：基于已有路线继续调整
- `POST /profile`：计算用户画像标签

## 整理说明

原目录中混有论文、PPT、图片、模型、虚拟环境和原始数据。这个目录是整理后的项目快照，适合作为之后上传 GitHub 的基础版本。
