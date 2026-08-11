# Project Structure

## 已整理内容

- `backend/app.py`：Flask 应用入口，只负责创建应用和注册路由。
- `backend/citywalk_app/config.py`：环境变量、日志和全局配置。
- `backend/citywalk_app/routes.py`：`/plan_route`、`/chat_route`、`/profile` 等接口。
- `backend/citywalk_app/sessions.py`：会话状态管理。
- `backend/citywalk_app/geo.py`：距离计算和 TSP 路径排序。
- `backend/citywalk_app/probability.py`：用户画像概率工具。
- `backend/citywalk_app/logging_utils.py`：接口日志格式化。
- `backend/citywalk_app/services/constraints.py`：用户约束解析。
- `backend/citywalk_app/services/gaode.py`：高德 POI 搜索和步行路线调用。
- `backend/citywalk_app/services/route_planner.py`：路线预校验、路线调整和时间距离约束。
- `backend/citywalk_app/services/llm.py`：LLM 调用、JSON 提取、路线生成和路线微调。
- `backend/citywalk_app/services/profile.py`：用户画像结果计算。
- `frontend/`：原 `1/frontend2` 的当前文件快照，不包含旧 `.git` 目录。
- `scripts/generate_dataset.py`：原 `test.py`，用于生成 POI 推荐数据集。
- `scripts/add_poi_tags.py`：原 `tag.py`，用于给 POI 添加分类标签。
- `scripts/merge_poi_csv.py`：原 `hebing.py`，用于合并 POI CSV。

## 未放入整理版的内容

- `1/backend/1/`：Python 虚拟环境，不应上传 GitHub。
- `model/`：模型权重和 Hugging Face 缓存，体积较大，不应直接上传。
- 根目录下的论文、PPT、Word、图片等材料：更适合归档到文档目录或网盘，不建议混入代码仓库。
- 原始 CSV / Excel：可能较大或含有隐私信息，默认保留在本地。

## 下一步建议

后端已经拆成基础模块。下一步可以继续补单元测试、接口示例和更细的错误返回格式。
