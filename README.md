# Agentic RAG 论文推荐系统

一个基于人工智能的智能学术论文推荐和问答平台，采用先进的Agent架构，整合了智能决策和RAG检索能力。

## 🚀 系统特色

### 🤖 智能Agent架构
- **状态机驱动**：基于状态机的Agent决策流程
- **智能查询分析**：自动分析用户查询意图和需求
- **动态决策**：根据查询类型决定是否使用RAG系统
- **容错机制**：具备失败重试和错误处理能力

### 📚 RAG检索系统
- **独立模块设计**：RAG作为可选工具被Agent调用
- **多维度匹配**：基于标题、摘要、作者、类别的综合相似度计算
- **智能查询扩展**：自动生成相关查询变体，提升搜索覆盖率
- **用户选择机制**：支持用户选择感兴趣的扩展查询进行搜索

### 💬 智能问答系统
- **Agent驱动回答**：基于查询分析决定回答策略
- **RAG增强回答**：当需要外部数据时自动调用RAG系统
- **上下文感知**：回答时引用具体的信息来源
- **智能摘要生成**：自动生成学术性论文摘要

### 🔧 统一LLM调用接口
- **集中管理**：所有LLM调用通过 `src/model/model.py` 统一接口
- **Prompt管理**：所有提示词通过 `src/model/prompt.py` 从yaml文件加载
- **灵活配置**：支持传入message和temperature参数，temperature有默认值
- **完整日志**：所有LLM调用都会记录到 `logs/model_calls.log`

### 🛡️ Prompt质量保障
- **重复key检测**：自动检测并警告重复定义的prompt key
- **格式验证**：验证每个prompt必须包含`template`字段
- **自动检查**：启动时自动检查prompt配置，有问题则阻止运行并提示用户
- **来源追踪**：记录每个prompt的来源文件，便于问题定位

## 📋 系统功能

### 🤖 Agent核心功能
- ✅ 智能查询分析和意图识别
- ✅ 动态决策是否使用RAG
- ✅ 状态机驱动的处理流程
- ✅ 失败重试和错误处理
- ✅ 多种回答策略（RAG增强、直接回答、默认响应）

### 📚 RAG系统功能
- ✅ 智能论文搜索和推荐
- ✅ 查询扩展和优化
- ✅ 论文详细摘要生成
- ✅ 基于论文内容的问答
- ✅ 相似论文推荐
- ✅ 用户选择扩展查询

### 💻 技术特性
- ✅ 本地 embedding 模型（无需网络）
- ✅ 多语言支持（中文、英文等）
- ✅ 响应式前端界面
- ✅ RESTful API 接口
- ✅ 配置化模型参数
- ✅ 向后兼容性（支持原有API）
- ✅ 统一LLM调用和日志记录
- ✅ Prompt配置自动验证

## 🛠️ 技术栈

### 后端技术
- **Python 3.8+** - 主要编程语言
- **Streamlit** - Web UI框架
- **SentenceTransformer** - 本地 embedding 模型
- **OpenRouter API** - LLM 模型接口
- **pgvector** - 向量数据库（PostgreSQL扩展）
- **PyMuPDF** - PDF处理
- **arxiv** - arXiv论文搜索
- **MarianMT** - 机器翻译模型

### 前端技术
- **Streamlit** - 交互式Web应用
- **响应式设计** - 支持移动端

### 依赖包
```bash
streamlit>=1.28.0
openai>=1.3.7
psycopg2-binary>=2.9.9
arxiv>=2.1.0
beautifulsoup4>=4.12.0
requests>=2.31.0
python-dotenv>=1.0.0
sentence-transformers>=2.2.2
torch>=2.0.1
numpy>=1.24.3
PyMuPDF>=1.23.0
pyyaml>=6.0
pandas>=2.0.0
transformers>=4.30.0
httpx>=0.25.0
```

## 🚀 快速开始

### 1. 环境准备

#### 安装依赖
```bash
cd agentic_rag_project
pip install -r requirements.txt
```

#### 配置数据库
确保PostgreSQL数据库已安装并运行，且已安装pgvector扩展：
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

#### 配置环境变量
复制 `.env.example` 并创建 `.env` 文件：
```bash
cp .env.example .env
```

编辑 `.env` 文件，设置必要的配置：
```bash
# 数据库配置
DATABASE_URL=postgresql://user:password@localhost:5432/agentic_rag

# OpenRouter API配置
OPENROUTER_API_KEY=your_openrouter_api_key_here
LLM_MODEL=anthropic/claude-3-haiku:free
TEMPERATURE=0.7

# 其他配置
DEBUG=false
LOG_LEVEL=INFO
```

### 2. 启动应用

```bash
# 启动Streamlit界面
streamlit run agent_ui.py
```

访问 http://localhost:8501 开始使用

## 📖 使用指南

### 搜索论文
1. 访问首页
2. 输入研究主题、关键词或问题描述
3. 系统会自动进行查询分析
4. Agent根据查询类型选择合适的工具（RAG、arXiv搜索等）
5. 查看推荐的论文列表

### 查看论文详情
1. 点击论文标题进入详情页
2. 查看论文基本信息和摘要
3. 在问答区域输入问题
4. 系统基于论文内容生成回答

### RAG问答系统
1. 在论文详情页的问答区域输入问题
2. 系统会基于论文摘要和内容生成详细回答
3. 回答会引用具体的信息来源
4. 支持论文翻译和详细总结

### Prompt配置检查
- 系统启动时会自动检查prompt配置
- 如果prompt配置有问题，会显示错误提示并阻止运行
- 无问题时系统正常运行，不显示额外提示

## 🔧 系统架构

### 项目结构

```
agentic_rag_project/
├── src/                          # 后端源码
│   ├── agent/                    # Agent模块
│   │   ├── agent.py             # 核心Agent类
│   │   └── __init__.py
│   ├── rag/                      # RAG系统模块
│   │   ├── rag_system.py        # RAG系统主类
│   │   ├── generator.py         # 生成器（摘要、问答）
│   │   ├── evaluator.py         # 答案评估
│   │   ├── query_expansion.py   # 查询扩展
│   │   ├── retriever.py         # 检索器
│   │   ├── database.py          # 向量数据库
│   │   ├── embedding.py         # Embedding服务
│   │   └── __init__.py
│   ├── model/                   # LLM模型模块
│   │   ├── model.py             # 统一LLM调用接口
│   │   ├── prompt.py            # Prompt管理模块（含验证）
│   │   └── prompt/              # Prompt模板
│   │       ├── system_prompt.yaml    # 系统提示词
│   │       ├── paper_summary.yaml    # 论文摘要模板
│   │       ├── question_answer.yaml  # 问答模板
│   │       ├── query_expansion.yaml # 查询扩展模板
│   │       ├── answer_evaluation.yaml # 答案评估模板
│   │       ├── paper_summarization.yaml # 论文总结模板
│   │       ├── chunk_relevance.yaml   # Chunk相关性评估
│   │       └── agent.yaml        # Agent专用模板
│   ├── external_tools/           # 外部工具
│   │   ├── external_tools.py     # arXiv搜索、翻译等
│   │   └── __init__.py
│   ├── config.py                # 配置管理
│   └── __init__.py
├── logs/                        # 日志文件
│   ├── agent.log                # Agent运行日志
│   ├── model_calls.log          # LLM调用日志
│   ├── database.log             # 数据库操作日志
│   ├── embedding.log            # Embedding日志
│   ├── evaluator.log            # 评估日志
│   ├── external_tools.log       # 外部工具日志
│   ├── generator.log            # 生成器日志
│   └── query_expansion.log      # 查询扩展日志
├── documents/                   # PDF文档存储
├── agent_ui.py                  # Streamlit UI入口
├── app.py                       # Flask应用入口
├── requirements.txt             # 依赖列表
├── .env                         # 环境配置
└── README.md                    # 项目说明
```

### Model模块架构

#### src/model/model.py
统一LLM调用接口，提供以下功能：
```python
from src.model.model import LLMModel

# 初始化模型
model = LLMModel(temperature=0.7)

# 使用系统提示词调用
response = model.call_with_system_prompt(
    system_prompt="你是一个助手",
    user_message="你好"
)

# 直接传入消息列表
response = model.call([
    {"role": "system", "content": "你是一个助手"},
    {"role": "user", "content": "你好"}
])
```

#### src/model/prompt.py
Prompt管理模块，从yaml文件加载和解析prompt模板，提供验证功能：
```python
from src.model.prompt import get_prompt, get_system_prompt, validate_prompts

# 获取用户prompt模板并格式化
prompt = get_prompt(
    'paper_summary',
    title=paper_data.get('title', ''),
    abstract=paper_data.get('abstract', '')
)

# 获取系统提示词
system_prompt = get_system_prompt('paper_analyzer')

# 验证所有prompt配置
errors, warnings = validate_prompts()
if errors:
    print("发现错误:", errors)
```

#### Prompt统一格式规范
```yaml
# 正确格式
query_analysis:
  template: |
    请分析以下用户查询：{original_query}
    请返回JSON格式...

# 错误格式（会被检测）
invalid_prompt: "这不是一个字典格式"

missing_template:
  title: "缺少template字段"
```

### 日志记录

#### LLM调用日志
所有LLM调用都会记录到 `logs/model_calls.log`：
```
2024-02-09T07:00:00.000000 - INFO - 调用类型: call_with_system_prompt
2024-02-09T07:00:00.000000 - INFO - LLM调用记录
2024-02-09T07:00:00.000000 - INFO - 时间戳: 2024-02-09T07:00:00
2024-02-09T07:00:00.000000 - INFO - Temperature: 0.7
2024-02-09T07:00:00.000000 - INFO - 消息内容:
2024-02-09T07:00:00.000000 - INFO - [system]: 你是...
2024-02-09T07:00:00.000000 - INFO - [user]: ...
2024-02-09T07:00:01.000000 - INFO - LLM调用成功，响应长度: 1234 字符
```

#### 各模块日志
- `logs/agent.log` - Agent决策和执行日志
- `logs/database.log` - 数据库操作日志
- `logs/embedding.log` - Embedding生成日志
- `logs/evaluator.log` - 答案评估日志
- `logs/generator.log` - 文本生成日志
- `logs/query_expansion.log` - 查询扩展日志
- `logs/external_tools.log` - 外部工具日志

## ⚙️ 配置说明

### 模型配置
```python
# src/config.py
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "anthropic/claude-3-haiku:free")
TEMPERATURE = float(os.getenv("TEMPERATURE", 0.7))
DATABASE_URL = os.getenv("DATABASE_URL", "")
```

### Embedding配置
- **模型**: paraphrase-multilingual-MiniLM-L12-v2 或 all-MiniLM-L6-v2
- **维度**: 384
- **特点**: 支持多语言，本地运行

### Prompt模板
所有prompt模板存储在 `src/model/prompt/` 目录下：

| 文件 | 用途 | 变量 |
|------|------|------|
| `system_prompt.yaml` | 系统提示词 | paper_analyzer, helpful_assistant, search_expert, evaluator, query_analysis_expert, decision_expert |
| `paper_summary.yaml` | 论文摘要生成 | title, abstract, authors, publish_date |
| `question_answer.yaml` | 基于上下文的问题回答 | question, context |
| `query_expansion.yaml` | 查询扩展 | original_query |
| `answer_evaluation.yaml` | 答案质量评估 | question, context, answer |
| `paper_summarization.yaml` | 论文详细总结 | content |
| `chunk_relevance.yaml` | Chunk相关性评估 | question, chunk_content |
| `agent.yaml` | Agent专用模板 | original_query, query_type, intent等 |

## 🔍 API 接口

### Agent专用接口

#### Agent搜索接口
```http
POST /api/agent/search
Content-Type: application/json

{
    "query": "机器学习在医疗诊断中的应用"
}
```

**响应示例：**
```json
{
    "state": "DONE",
    "action": "USE_RAG",
    "response": "基于RAG检索结果的详细回答...",
    "rag_used": true,
    "retry_count": 0
}
```

#### Streamlit界面接口
通过 `agent_ui.py` 提供完整的Web界面，支持：
- 论文搜索和浏览
- 论文详情查看
- RAG问答
- 论文翻译和总结
- Prompt配置自动检查

### RAG系统接口

#### 搜索接口
```http
POST /api/search
Content-Type: application/json

{
    "query": "机器学习",
    "user_selections": [0, 2, 4]
}
```

#### 查询扩展接口
```http
POST /api/query_expansion
Content-Type: application/json

{
    "query": "深度学习在医疗影像中的应用"
}
```

#### 问答接口
```http
POST /api/paper/{paper_id}/question
Content-Type: application/json

{
    "question": "这篇论文的主要贡献是什么？"
}
```

## 🐛 故障排除

### 常见问题

1. **模型加载失败**
   - 检查网络连接
   - 确认 SentenceTransformer 模型下载完成
   - 查看日志文件获取详细错误信息

2. **API 调用失败**
   - 检查 OPENROUTER_API_KEY 配置
   - 确认 OpenRouter 服务可用
   - 检查网络连接和防火墙设置

3. **Prompt加载失败**
   - 确认 `src/model/prompt/` 目录下的yaml文件存在
   - 检查yaml文件格式是否正确
   - 确保每个prompt都包含 `template` 字段
   - 避免在多个文件中定义相同的prompt key
   - 查看 `logs/model_calls.log` 获取详细日志

4. **数据库连接失败**
   - 确认 PostgreSQL 数据库已启动
   - 检查数据库凭据是否正确
   - 确认 pgvector 扩展已安装

### 日志查看
```bash
# 查看LLM调用日志
tail -f logs/model_calls.log

# 查看Agent运行日志
tail -f logs/agent.log

# 查看RAG系统日志
tail -f logs/rag_app.log

# 查看外部工具日志
tail -f logs/external_tools.log
```

### Prompt配置问题排查
```bash
# 验证prompt配置
python -c "
from src.model.prompt import validate_prompts, get_prompts_diagnostics
errors, warnings = validate_prompts()
if errors:
    print('Errors:', errors)
if warnings:
    print('Warnings:', warnings)
print(get_prompts_diagnostics())
"
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

### 开发环境设置
1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 创建 Pull Request

### 代码规范
- 遵循 PEP 8 代码规范
- 添加必要的注释和文档
- 确保代码可读性和可维护性
- 新增prompt请添加到对应的yaml文件中
- 确保prompt格式符合规范（包含template字段）

### 添加新的Prompt模板
1. 在 `src/model/prompt/` 下创建或编辑yaml文件
2. 确保格式正确：
```yaml
new_prompt_key:
  template: |
    你的prompt模板内容，使用{variable}引用变量
```
3. 不要与其他文件的key重复
4. 测试验证配置是否正确

## 📄 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

## 🙏 致谢

感谢以下项目和资源：
- SentenceTransformer - 优秀的本地 embedding 模型
- OpenRouter - 统一的 LLM API 接口
- Streamlit - 交互式Web应用框架
- arXiv - 学术论文数据库
- Hugging Face Transformers - 机器翻译模型

---

**Agentic RAG 论文推荐系统** - 让学术研究更智能、更高效！
