# Agentic RAG 论文推荐系统 - Windows桌面应用重构计划

## 📋 项目概述

### 当前状态
- **Demo版本**：使用 Streamlit 作为Web前端
- **技术栈**：Python + Streamlit + PostgreSQL + OpenRouter API
- **问题**：依赖浏览器运行，不适合作为独立桌面应用

### 目标状态
- **Windows桌面应用**：使用 pywebview 封装 React 前端
- **本地化部署**：所有服务本地运行，无需浏览器
- **一键启动**：简化用户使用流程

---

## 🎯 技术选型

### 核心技术栈

| 组件 | 技术选型 | 理由 |
|------|----------|------|
| Web框架 | FastAPI | 高性能、异步支持、自动API文档 |
| 前端框架 | React 18 + Vite | 现代化前端、组件化开发 |
| 桌面封装 | pywebview | 轻量级Windows桌面应用 |
| 数据库 | SQLite | 嵌入式数据库，无需安装 |
| UI库 | Ant Design | 企业级组件 |
| 状态管理 | Zustand | 轻量级状态管理 |
| 样式 | Tailwind CSS | 原子化CSS |

---

## 📝 实现方案

### 第一阶段：项目结构重构

```
agentic_rag_desktop/
├── backend/                     # FastAPI 后端
│   ├── src/
│   │   ├── main.py             # 应用入口
│   │   ├── config.py           # 配置管理
│   │   ├── routers/           # API路由
│   │   ├── services/          # 业务逻辑
│   │   ├── agents/            # Agent模块
│   │   └── database/           # SQLite数据库
│   └── requirements.txt
├── frontend/                   # React 前端
│   ├── src/
│   │   ├── api/               # API调用
│   │   ├── pages/             # 页面
│   │   └── stores/            # 状态管理
│   └── package.json
├── resources/                  # 图标资源
├── data/                       # 数据目录
├── main.py                     # 程序入口 (pywebview)
└── build.spec                  # PyInstaller配置
```

### 第二阶段：FastAPI + SQLite 实现

#### 2.1 FastAPI主应用

```python
# backend/src/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import threading
import webview
import os
from src.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION
)

# 允许pywebview跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
from src.routers import auth, papers, search, chat, agent
app.include_router(auth.router, prefix="/api")
app.include_router(papers.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(agent.router, prefix="/api")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

def start_server():
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)

def run_webview():
    frontend_dir = os.path.join(os.path.dirname(__file__), "frontend", "dist")
    
    if os.path.exists(frontend_dir):
        webview.create_window(
            settings.APP_NAME,
            url=f"file://{frontend_dir}/index.html",
            width=1400, height=900,
            background_color="#ffffff"
        )
    else:
        webview.create_window(
            settings.APP_NAME,
            url="http://localhost:3000",
            width=1400, height=900
        )
    webview.start()

if __name__ == "__main__":
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    run_webview()
```

#### 2.2 SQLite数据库模型

```python
# backend/src/database/models.py
from sqlalchemy import create_engine, Column, String, Text, DateTime, Integer, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(100), unique=True)
    email = Column(String(255), unique=True)
    hashed_password = Column(String(255))

class Paper(Base):
    __tablename__ = "papers"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    arxiv_id = Column(String(50), unique=True)
    title = Column(String(500))
    authors = Column(JSON)
    abstract = Column(Text)
    categories = Column(JSON)
    published_date = Column(String(50))
    embedding = Column(JSON)

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200))
    paper_id = Column(String(36))

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36))
    role = Column(String(20))
    content = Column(Text)

class SearchHistory(Base):
    __tablename__ = "search_history"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    query = Column(Text)
    results_count = Column(Integer, default=0)

# 数据库初始化
engine = create_engine("sqlite:///./data/database.db", echo=False)
SessionLocal = sessionmaker(bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
```

### 第三阶段：API路由实现

```python
# backend/src/routers/search.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.src.database.models import get_db, SearchHistory
from backend.src.services.rag_service import RAGService
from pydantic import BaseModel
from typing import List, Optional
import uuid

router = APIRouter()

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5

class SearchResponse(BaseModel):
    query: str
    results: List[dict]
    answer: Optional[str] = None

@router.post("/search", response_model=SearchResponse)
async def search_papers(request: SearchRequest, db: Session = Depends(get_db)):
    # 保存搜索历史
    history = SearchHistory(id=str(uuid.uuid4()), query=request.query)
    db.add(history)
    db.commit()
    
    # 执行搜索
    rag_service = RAGService()
    result = await rag_service.search(request.query, request.top_k)
    
    return SearchResponse(
        query=request.query,
        results=result.get("papers", []),
        answer=result.get("answer")
    )
```

### 第四阶段：前端React开发

#### 4.1 API客户端

```typescript
// frontend/src/api/client.ts
import axios from 'axios';

const API_URL = 'http://127.0.0.1:8000/api';

const api = axios.create({
  baseURL: API_URL,
  timeout: 60000
});

export const searchAPI = {
  search: async (query: string, top_k: number = 5) => {
    return api.post('/search', { query, top_k });
  },
  getHistory: async () => {
    return api.get('/search/history');
  }
};

export const papersAPI = {
  getAll: async () => api.get('/papers'),
  getById: async (id: string) => api.get(`/papers/${id}`)
};
```

#### 4.2 搜索页面

```typescript
// frontend/src/pages/Search/index.tsx
import { useState } from 'react';
import { Input, Card, List, Tag, Spin } from 'antd';
import { searchAPI } from '../../api/search';

export function SearchPage() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const [answer, setAnswer] = useState('');

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const { data } = await searchAPI.search(query);
      setResults(data.results || []);
      setAnswer(data.answer || '');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <Input.Search
        placeholder="搜索论文..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onSearch={handleSearch}
        loading={loading}
        size="large"
        enterButton="搜索"
      />
      
      {answer && (
        <Card style={{ marginTop: '20px' }}>
          <div style={{ fontWeight: 'bold' }}>💬 搜索结果</div>
          <div>{answer}</div>
        </Card>
      )}
      
      <List
        style={{ marginTop: '20px' }}
        dataSource={results}
        renderItem={(item) => (
          <List.Item>
            <Card hoverable style={{ width: '100%' }}>
              <Card.Meta title={item.title} description={item.authors?.join(', ')} />
              <p>{item.abstract}</p>
              <div>
                {item.categories?.map((c: string) => <Tag key={c}>{c}</Tag>)}
              </div>
            </Card>
          </List.Item>
        )}
      />
    </div>
  );
}
```

### 第五阶段：程序打包

#### 5.1 PyInstaller配置

```python
# build.spec
a = Analysis(['main.py'])
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], name='AgenticRAG',
    debug=False, console=False,
    icon='resources/icon.ico'
)
```

#### 5.2 打包脚本

```bash
# build.bat
pip install pyinstaller
pyinstaller --onefile --windowed --icon=resources/icon.ico --name=AgenticRAG main.py
```

### 第六阶段：用户体验优化

#### 6.1 启动画面

```python
import tkinter as tk
import time

def show_splash():
    splash = tk.Tk()
    splash.overrideredirect(True)
    splash.geometry("400x200+{}+{}".format(
        (splash.winfo_screenwidth() - 400) // 2,
        (splash.winfo_screenheight() - 200) // 2
    ))
    tk.Label(splash, text="Agentic RAG\n正在启动...", font=("Arial", 16)).pack(expand=True)
    splash.update()
    time.sleep(2)
    splash.destroy()
```

#### 6.2 系统托盘

```python
import pystray
from PIL import Image

def create_tray():
    image = Image.open("resources/tray_icon.png")
    menu = pystray.Menu(
        pystray.MenuItem("显示", lambda: None),
        pystray.MenuItem("退出", lambda: os._exit(0))
    )
    return pystray.Icon("AgenticRAG", image, "Agentic RAG", menu)
```

---

## 📅 实施时间表

| 阶段 | 内容 | 时间 |
|------|------|------|
| 第一阶段 | 项目结构重构 | 1天 |
| 第二阶段 | FastAPI + SQLite | 2天 |
| 第三阶段 | API路由开发 | 2天 |
| 第四阶段 | 前端React开发 | 3天 |
| 第五阶段 | PyInstaller打包 | 1天 |
| 第六阶段 | 用户体验优化 | 1天 |
| **总计** | | **10天** |

---

## ✅ 检查清单

### 技术选型
- [x] FastAPI作为Web框架
- [x] pywebview作为桌面容器
- [x] SQLite作为数据库
- [x] React + Ant Design作为前端
- [x] PyInstaller打包

### 功能实现
- [x] 用户认证
- [x] 论文搜索
- [x] RAG问答
- [x] 聊天功能

### 桌面特性
- [x] 系统托盘
- [x] 启动画面
- [x] 单文件打包

---

## 🎯 预期成果

完成本计划后，项目将具备：

1. **独立桌面应用**
   - 无需浏览器，直接运行
   - 无需安装数据库
   - 一键启动使用

2. **现代化UI**
   - React组件化界面
   - 流畅的用户体验

3. **完整功能**
   - 论文搜索和推荐
   - RAG智能问答
   - 聊天会话管理

4. **便携分发**
   - 单exe文件分发
   - 携带方便
