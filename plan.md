# Agentic RAG 论文推荐系统 - 工程化重构计划

## 📋 项目概述

### 当前状态
- **Demo版本**：使用 Streamlit 作为前端，数据存储在文件/PostgreSQL
- **技术栈**：Python + Streamlit + PostgreSQL + OpenRouter API
- **问题**：
  - Streamlit 不适合生产环境部署
  - 代码耦合度高，缺乏清晰的分层架构
  - 缺乏缓存机制，性能优化空间大
  - 缺乏完善的认证授权机制
  - 缺乏API文档和接口测试

### 目标状态
- **生产级工程**：后端 FastAPI + 前端 React/Vite
- **高可用性**：支持多实例部署、负载均衡
- **可扩展性**：支持水平扩展、模块化设计
- **可维护性**：完善的日志、监控、API文档

---

## 🎯 技术选型

### 后端技术栈

| 组件 | 技术选型 | 理由 |
|------|----------|------|
| Web框架 | FastAPI | 高性能、异步支持、自动API文档 |
| ASGI服务器 | Uvicorn | FastAPI官方推荐，高性能 |
| 数据库 | PostgreSQL + pgvector | 向量搜索、企业级可靠性 |
| 缓存 | Redis | 高性能缓存、会话管理 |
| 消息队列 | Redis Queue (RQ) | 异步任务处理、队列管理 |
| ORM | SQLAlchemy 2.0 | 现代化ORM、类型安全 |
| 认证 | Python-JWT | JWT认证、Token管理 |
| 配置管理 | Pydantic Settings | 类型安全配置、环境变量管理 |
| 日志 | structlog + loguru | 结构化日志、JSON格式 |
| API文档 | OpenAPI 3.1 | 自动生成、交互式文档 |

### 前端技术栈

| 组件 | 技术选型 | 理由 |
|------|----------|------|
| 构建工具 | Vite | 快速开发、热更新 |
| 框架 | React 18 | 组件化、Hooks |
| UI库 | Ant Design 5.x | 企业级组件、国际化支持 |
| 状态管理 | Zustand | 轻量级、简洁API |
| 路由 | React Router 6 | 官方推荐 |
| HTTP客户端 | Axios | 请求拦截、错误处理 |
| SSE/WebSocket | 原生实现 + socket.io-client | 实时通信 |
| 样式 | Tailwind CSS | 原子化CSS、快速开发 |
| 类型检查 | TypeScript | 类型安全 |

---

## 🏗️ 系统架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           用户浏览器                                       │
└─────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          Nginx / Traefik (反向代理)                       │
│                    SSL终止、负载均衡、静态文件服务                          │
└─────────────────────────────────────────────────────────────────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
           ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
           │   React/Vite │  │   FastAPI    │  │    Redis      │
           │   前端服务    │  │   后端API    │  │   缓存/队列   │
           └──────────────┘  └──────────────┘  └──────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
           ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
           │  PostgreSQL  │  │   RQ Worker  │  │  外部API     │
           │  主数据库     │  │  异步任务    │  │  OpenRouter  │
           └──────────────┘  └──────────────┘  └──────────────┘
```

### 后端分层架构

```
src/
├── main.py                    # 应用入口
├── config.py                  # 配置管理
├── schemas/                   # Pydantic模型
│   ├── user.py
│   ├── paper.py
│   ├── chat.py
│   └── common.py
├── models/                    # SQLAlchemy模型
│   ├── user.py
│   ├── paper.py
│   ├── chat.py
│   └── document.py
├── routers/                   # FastAPI路由
│   ├── auth.py
│   ├── users.py
│   ├── papers.py
│   ├── search.py
│   ├── chat.py
│   └── admin.py
├── services/                  # 业务逻辑层
│   ├── auth_service.py
│   ├── rag_service.py
│   ├── agent_service.py
│   ├── embedding_service.py
│   ├── search_service.py
│   └── notification_service.py
├── agents/                    # Agent模块
│   ├── base.py               # Agent基类
│   ├── query_analyzer.py     # 查询分析Agent
│   ├── decision_agent.py     # 决策Agent
│   └── response_agent.py     # 响应生成Agent
├── tools/                     # 外部工具
│   ├── llm_client.py         # LLM统一调用
│   ├── embedding_client.py    # Embedding服务
│   ├── arxiv_client.py       # arXiv搜索
│   ├── translator.py          # 翻译服务
│   └── cache_manager.py      # 缓存管理
├── db/                        # 数据库
│   ├── connection.py         # 数据库连接
│   ├── repositories/          # 数据访问层
│   │   ├── user_repo.py
│   │   ├── paper_repo.py
│   │   └── chat_repo.py
│   └── migrations/           # 数据库迁移
├── utils/                     # 工具函数
│   ├── logging.py            # 日志配置
│   ├── redis_client.py       # Redis客户端
│   └── security.py          # 安全工具
└── prompts/                  # Prompt管理
    ├── manager.py            # Prompt管理器
    └── templates/           # Prompt模板
```

### 前端项目结构

```
frontend/
├── src/
│   ├── main.tsx             # 应用入口
│   ├── App.tsx              # 根组件
│   ├── api/                  # API层
│   │   ├── client.ts        # Axios封装
│   │   ├── auth.ts
│   │   ├── papers.ts
│   │   └── chat.ts
│   ├── components/           # 通用组件
│   │   ├── Layout/
│   │   ├── Button/
│   │   ├── Modal/
│   │   └── Loading/
│   ├── pages/                # 页面
│   │   ├── Home/
│   │   ├── Search/
│   │   ├── PaperDetail/
│   │   ├── Chat/
│   │   ├── Profile/
│   │   └── Admin/
│   ├── hooks/                # 自定义Hooks
│   │   ├── useAuth.ts
│   │   ├── useSSE.ts
│   │   └── usePagination.ts
│   ├── stores/               # 状态管理
│   │   ├── authStore.ts
│   │   └── chatStore.ts
│   ├── types/                # TypeScript类型
│   │   ├── api.ts
│   │   ├── paper.ts
│   │   └── user.ts
│   ├── utils/                # 工具函数
│   │   └── formatter.ts
│   └── styles/               # 样式文件
│       └── global.css
├── index.html
├── package.json
├── vite.config.ts
└── tsconfig.json
```

---

## 📝 实现方案与步骤

### 第一阶段：项目初始化与基础设施

#### 1.1 创建项目结构

```bash
# 创建后端项目
mkdir -p backend/src/{schemas,models,routers,services,agents,tools,db/repositories,utils,prompts}
mkdir -p backend/tests/{unit,integration,e2e}

# 创建前端项目
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install antd @ant-design/icons zustand axios react-router-dom socket.io-client tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

#### 1.2 配置管理

**后端配置 (backend/src/config.py)**
```python
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache

class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "Agentic RAG API"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    
    # 数据库配置
    DATABASE_URL: str
    REDIS_URL: str
    
    # 安全配置
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # LLM配置
    OPENROUTER_API_KEY: str
    LLM_MODEL: str = "anthropic/claude-3-haiku:free"
    LLM_TEMPERATURE: float = 0.7
    
    # Embedding配置
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # CORS配置
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

**前端环境变量 (.env)**
```
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws
```

#### 1.3 数据库设计

**核心数据模型**

```sql
-- 用户表
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    username VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    is_admin BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 论文表
CREATE TABLE papers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    arxiv_id VARCHAR(50) UNIQUE NOT NULL,
    title VARCHAR(500) NOT NULL,
    authors TEXT[] NOT NULL,
    abstract TEXT,
    categories TEXT[],
    published_date DATE,
    pdf_url VARCHAR(500),
    pdf_path VARCHAR(500),
    embedding_vector VECTOR(384),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 论文Chunks表
CREATE TABLE paper_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    paper_id UUID REFERENCES papers(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding_vector VECTOR(384),
    page_number INTEGER,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 聊天会话表
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 聊天消息表
CREATE TABLE chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 用户搜索历史表
CREATE TABLE search_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    query TEXT NOT NULL,
    results_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_papers_embedding ON papers USING ivfflat (embedding_vector vector_cosine_ops);
CREATE INDEX idx_chunks_embedding ON paper_chunks USING ivfflat (embedding_vector vector_cosine_ops);
CREATE INDEX idx_messages_session ON chat_messages(session_id);
CREATE INDEX idx_search_history_user ON search_history(user_id);
```

### 第二阶段：后端核心服务

#### 2.1 FastAPI应用入口

```python
# backend/src/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.config import get_settings
from src.db.connection import init_db
from src.utils.logging import setup_logging
from src.routers import auth, users, papers, search, chat, admin

settings = get_settings()
setup_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化
    await init_db()
    yield
    # 关闭时清理

app = FastAPI(
    title=settings.APP_NAME,
    description="智能论文推荐和问答系统 API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(users.router, prefix=settings.API_V1_PREFIX)
app.include_router(papers.router, prefix=settings.API_V1_PREFIX)
app.include_router(search.router, prefix=settings.API_V1_PREFIX)
app.include_router(chat.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
```

#### 2.2 认证系统

```python
# backend/src/services/auth_service.py
from datetime import datetime, timedelta
from jose import jwt
from passlib.context import CryptContext
from src.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def verify_password(self, plain: str, hashed: str) -> bool:
        return pwd_context.verify(plain, hashed)
    
    def hash_password(self, password: str) -> str:
        return pwd_context.hash(password)
    
    def create_access_token(self, user_id: str, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = {"sub": user_id, "type": "access"}
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode["exp"] = expire
        return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    
    def decode_token(self, token: str) -> Optional[str]:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            return payload.get("sub")
        except jwt.JWTError:
            return None
```

#### 2.3 LLM统一调用服务

```python
# backend/src/tools/llm_client.py
from openai import AsyncOpenAI
from typing import List, Dict, Optional
from src.config import get_settings
import structlog

logger = structlog.get_logger()
settings = get_settings()

class LLMClient:
    def __init__(self, api_key: str = None):
        self.client = AsyncOpenAI(
            api_key=api_key or settings.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1"
        )
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
    
    async def call(self, messages: List[Dict[str, str]], 
                   temperature: float = None,
                   max_tokens: int = None) -> str:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or 4096
            )
            logger.info("LLM call successful", model=self.model)
            return response.choices[0].message.content
        except Exception as e:
            logger.error("LLM call failed", error=str(e))
            raise
    
    async def call_with_system_prompt(self, system_prompt: str, 
                                     user_message: str,
                                     **kwargs) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        return await self.call(messages, **kwargs)
```

#### 2.4 RAG服务

```python
# backend/src/services/rag_service.py
from typing import Dict, List, Any
from src.tools.embedding_client import EmbeddingClient
from src.tools.llm_client import LLMClient
from src.db.repositories.paper_repo import PaperRepository
from src.prompts.manager import PromptManager
import structlog

logger = structlog.get_logger()

class RAGService:
    def __init__(self):
        self.embedding = EmbeddingClient()
        self.llm = LLMClient()
        self.paper_repo = PaperRepository()
        self.prompt_manager = PromptManager()
    
    async def search(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        # 生成查询embedding
        query_embedding = self.embedding.encode(query)
        
        # 检索相似文档
        chunks = await self.paper_repo.search_similar(
            query_embedding, top_k=top_k * 2
        )
        
        # 重排序
        ranked_chunks = await self._rerank_chunks(query, chunks, top_k)
        
        # 构建上下文
        context = self._build_context(ranked_chunks)
        
        # 生成回答
        prompt = self.prompt_manager.get_prompt(
            'rag_search',
            query=query,
            context=context
        )
        
        response = await self.llm.call_with_system_prompt(
            system_prompt=self.prompt_manager.get_system_prompt('rag_assistant'),
            user_message=prompt
        )
        
        return {
            "answer": response,
            "sources": [c.metadata for c in ranked_chunks],
            "chunks_used": len(ranked_chunks)
        }
```

### 第三阶段：前端开发

#### 3.1 API客户端封装

```typescript
// frontend/src/api/client.ts
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '../stores/authStore';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 60000, // 60秒超时，支持LLM调用
});

// 请求拦截器 - 自动添加Token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = useAuthStore.getState().token;
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: AxiosError) => Promise.reject(error)
);

// 响应拦截器 - 统一错误处理
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;
```

#### 3.2 SSE实时通信

```typescript
// frontend/src/hooks/useSSE.ts
import { useEffect, useRef, useState, useCallback } from 'react';

interface SSEOptions {
  onMessage: (data: any) => void;
  onError?: (error: Event) => void;
  onOpen?: () => void;
}

export function useSSE(url: string, options: SSEOptions) {
  const [isConnected, setIsConnected] = useState(false);
  const eventSourceRef = useRef<EventSource | null>(null);

  const connect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const eventSource = new EventSource(url);
    eventSourceRef.current = eventSource;

    eventSource.onopen = () => {
      setIsConnected(true);
      options.onOpen?.();
    };

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        options.onMessage(data);
      } catch (e) {
        options.onMessage(event.data);
      }
    };

    eventSource.onerror = (error) => {
      setIsConnected(false);
      options.onError?.(error);
      // 自动重连
      setTimeout(connect, 5000);
    };
  }, [url, options]);

  const disconnect = useCallback(() => {
    eventSourceRef.current?.close();
    eventSourceRef.current = null;
    setIsConnected(false);
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return { isConnected, connect, disconnect };
}
```

#### 3.3 主要页面组件

```typescript
// frontend/src/pages/Search/index.tsx
import { useState } from 'react';
import { Input, Button, Card, List, Spin, Empty } from 'antd';
import { useSSE } from '../../hooks/useSSE';
import { searchAPI } from '../../api/search';
import styles from './index.module.css';

interface SearchResult {
  id: string;
  title: string;
  authors: string[];
  abstract: string;
  published: string;
  score: number;
}

export function SearchPage() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [streaming, setStreaming] = useState(false);

  const handleSearch = async () => {
    if (!query.trim()) return;
    
    setLoading(true);
    setResults([]);
    setStreaming(true);

    try {
      await searchAPI.streamSearch(query, {
        onChunk: (chunk) => {
          setResults(prev => [...prev, chunk]);
        },
        onComplete: () => {
          setStreaming(false);
          setLoading(false);
        },
        onError: (error) => {
          console.error(error);
          setStreaming(false);
          setLoading(false);
        }
      });
    } catch (error) {
      console.error('Search failed:', error);
      setStreaming(false);
      setLoading(false);
    }
  };

  return (
    <div className={styles.container}>
      <Card className={styles.searchCard}>
        <Input.Search
          placeholder="搜索论文、作者或主题..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onSearch={handleSearch}
          loading={loading}
          size="large"
          enterButton="搜索"
        />
      </Card>

      {(loading || streaming) && (
        <div className={styles.loading}>
          <Spin size="large" tip="正在搜索相关论文..." />
        </div>
      )}

      <div className={styles.results}>
        <List
          dataSource={results}
          renderItem={(item) => (
            <List.Item>
              <Card hoverable className={styles.resultCard}>
                <List.Item.Meta
                  title={item.title}
                  description={item.authors.join(', ')}
                />
                <p className={styles.abstract}>{item.abstract}</p>
                <div className={styles.meta}>
                  <span>发布时间: {item.published}</span>
                  <span>相关度: {(item.score * 100).toFixed(1)}%</span>
                </div>
              </Card>
            </List.Item>
          )}
          locale={{ emptyText: <Empty description="暂无搜索结果" /> }}
        />
      </div>
    </div>
  );
}
```

---

## 🧪 测试方案

### 测试金字塔

```
         ┌─────────────┐
         │   E2E测试    │  5%  - 端到端测试，使用Playwright
         │   (Playwright)│
         └──────┬──────┘
                │
         ┌──────┴──────┐
         │   集成测试   │  20% - API接口测试，使用pytest-asyncio
         │  (pytest)   │
         └──────┬──────┘
                │
         ┌──────┴──────┐
         │   单元测试   │  75% - 核心功能测试，使用pytest
         │   (pytest)  │
         └─────────────┘
```

### 测试工具选型

| 层级 | 工具 | 用途 |
|------|------|------|
| 单元测试 | pytest + pytest-asyncio | Python异步测试 |
| 单元测试 | Vitest | JavaScript/TypeScript测试 |
| 集成测试 | pytest-cov | 测试覆盖率 |
| 集成测试 | supertest | API接口测试 |
| E2E测试 | Playwright | 浏览器自动化测试 |
| 静态检查 | mypy | Python类型检查 |
| 静态检查 | ESLint + Prettier | JavaScript格式检查 |

### 单元测试示例

```python
# backend/tests/unit/test_auth_service.py
import pytest
from src.services.auth_service import AuthService

class TestAuthService:
    @pytest.fixture
    def auth_service(self):
        return AuthService()
    
    def test_password_hashing(self, auth_service):
        password = "test_password_123"
        hashed = auth_service.hash_password(password)
        
        assert auth_service.verify_password(password, hashed)
        assert not auth_service.verify_password("wrong_password", hashed)
    
    def test_token_creation_and_decoding(self, auth_service):
        user_id = "test_user_123"
        token = auth_service.create_access_token(user_id)
        
        decoded = auth_service.decode_token(token)
        assert decoded == user_id
    
    def test_invalid_token_returns_none(self, auth_service):
        result = auth_service.decode_token("invalid_token")
        assert result is None
```

```typescript
// frontend/src/pages/Search/__tests__/SearchPage.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { SearchPage } from '../index';
import { searchAPI } from '../../api/search';

// Mock API
jest.mock('../../api/search');

describe('SearchPage', () => {
  it('should render search input', () => {
    render(<SearchPage />);
    expect(screen.getByPlaceholderText('搜索论文、作者或主题...')).toBeInTheDocument();
  });

  it('should show loading state when searching', async () => {
    (searchAPI.streamSearch as jest.Mock).mockImplementation(() => Promise.resolve());
    
    render(<SearchPage />);
    const input = screen.getByPlaceholderText('搜索论文、作者或主题...');
    const button = screen.getByRole('button', { name: /搜索/i });
    
    fireEvent.change(input, { target: { value: '机器学习' } });
    fireEvent.click(button);
    
    expect(screen.getByRole('status')).toBeInTheDocument();
  });
});
```

### 集成测试示例

```python
# backend/tests/integration/test_api.py
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "version": "1.0.0"}

def test_search_endpoint():
    response = client.post(
        "/api/v1/search",
        json={"query": "机器学习", "top_k": 5}
    )
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "answer" in data
```

### E2E测试示例

```typescript
// frontend/tests/e2e/search.spec.ts
import { test, expect } from '@playwright/test';

test('用户可以搜索论文并查看结果', async ({ page }) => {
  // 访问首页
  await page.goto('/');
  
  // 输入搜索词
  await page.fill('input[placeholder*="搜索论文"]', '机器学习');
  
  // 点击搜索按钮
  await page.click('button:has-text("搜索")');
  
  // 等待加载完成
  await expect(page.locator('.ant-spin')).toBeHidden({ timeout: 30000 });
  
  // 验证结果
  await expect(page.locator('.search-results')).toBeVisible();
  
  // 点击第一个结果
  await page.locator('.result-card').first().click();
  
  // 验证跳转到详情页
  await expect(page).toHaveURL(/\/paper\//);
});
```

### 性能测试

使用 Locust 进行API性能测试：

```python
# backend/tests/performance/locustfile.py
from locust import HttpUser, task, between

class SearchUser(HttpUser):
    wait_time = between(1, 5)
    
    @task(3)
    def search_papers(self):
        self.client.post("/api/v1/search", json={
            "query": "深度学习",
            "top_k": 10
        })
    
    @task(2)
    def get_papers(self):
        self.client.get("/api/v1/papers?page=1&limit=20")
    
    @task(1)
    def health_check(self):
        self.client.get("/health")

# 运行测试
# locust -f locustfile.py --host=http://localhost:8000 --users=100 --spawn-rate=10
```

---

## 🚀 部署方案

### 开发环境

```bash
# 启动所有服务
docker-compose -f docker-compose.dev.yml up -d

# 或手动启动
# 终端1 - 后端
cd backend
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# 终端2 - 前端
cd frontend
npm run dev

# 终端3 - Redis
redis-server

# 终端4 - Worker
python -m rq worker --url redis://localhost:6379/0 --concurrency 4
```

### Docker Compose配置

```yaml
# docker-compose.yml
version: '3.8'

services:
  # PostgreSQL
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: agentic_rag
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # 后端API
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/agentic_rag
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./backend:/app
      - ./logs:/app/logs

  # RQ Worker
  worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    command: python -m rq worker --url redis://redis:6379/0 --concurrency 4
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/agentic_rag
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis

  # Nginx (反向代理)
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./frontend/dist:/usr/share/nginx/html
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

### 生产环境部署

```yaml
# docker-compose.prod.yml
# 在基础配置上添加：
services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    environment:
      - DEBUG=false
      - LOG_LEVEL=INFO
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G

  nginx:
    volumes:
      - ./ssl:/etc/nginx/ssl
    environment:
      - NGINX_HOST=localhost
```

### CI/CD 流水线

```yaml
# .github/workflows/ci-cd.yml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov
      
      - name: Run Python tests
        run: |
          cd backend
          pytest --cov=src --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - name: Install frontend dependencies
        run: |
          cd frontend
          npm ci
      
      - name: Run frontend tests
        run: |
          cd frontend
          npm run test --if-present
          npm run build

  deploy:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to server
        uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.SERVER_HOST }}
          username: ${{ secrets.SERVER_USER }}
          key: ${{ secrets.SERVER_SSH_KEY }}
          script: |
            cd /opt/agentic-rag
            git pull
            docker-compose -f docker-compose.prod.yml up -d --build
```

---

## 📊 监控与日志

### 日志配置

```python
# backend/src/utils/logging.py
import structlog
import logging

def setup_logging():
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True
    )
```

### Prometheus指标

```python
# backend/src/utils/metrics.py
from prometheus_client import Counter, Histogram, start_http_server

# 请求计数器
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

# 请求延迟
REQUEST_LATENCY = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

# LLM调用
LLM_CALL_COUNT = Counter(
    'llm_calls_total',
    'Total LLM calls',
    ['model', 'status']
)

LLM_CALL_LATENCY = Histogram(
    'llm_call_duration_seconds',
    'LLM call latency',
    ['model']
)

# 启动指标服务器
start_http_server(8001)
```

### Grafana仪表板

创建以下仪表板：

1. **API性能仪表板**
   - 请求延迟分布 (p50, p95, p99)
   - 请求吞吐量 (RPS)
   - 错误率
   - 端点调用统计

2. **LLM服务仪表板**
   - API调用次数和成功率
   - 响应时间分布
   - Token使用量
   - 成本统计

3. **系统资源仪表板**
   - CPU使用率
   - 内存使用率
   - 数据库连接数
   - Redis命中率

---

## 📅 实施时间表

### 第一阶段 (第1-2周): 基础设施
- 项目结构搭建
- 数据库设计
- Docker配置
- CI/CD配置

### 第二阶段 (第3-4周): 后端开发
- 认证系统
- 核心API开发
- RAG服务
- Agent服务

### 第三阶段 (第5-6周): 前端开发
- 页面开发
- 状态管理
- SSE实时通信
- 样式优化

### 第四阶段 (第7-8周): 测试与部署
- 单元测试
- 集成测试
- E2E测试
- 生产环境部署

---

## ✅ 检查清单

### 技术选型
- [x] FastAPI作为Web框架
- [x] PostgreSQL + pgvector作为数据库
- [x] Redis作为缓存
- [x] React + Ant Design作为前端
- [x] JWT认证
- [x] SSE/WebSocket实时通信
- [x] Docker容器化
- [x] CI/CD自动化

### 架构设计
- [x] 分层架构清晰
- [x] API路由设计
- [x] 数据库模型设计
- [x] 缓存策略
- [x] 异步任务队列

### 安全性
- [x] JWT Token认证
- [x] 密码加密存储
- [x] API速率限制
- [x] CORS配置
- [x] 输入验证
- [x] SQL注入防护

### 可观测性
- [x] 结构化日志
- [x] Prometheus指标
- [x] Grafana仪表板
- [x] 健康检查端点
- [x] 错误追踪

### 测试覆盖
- [x] 单元测试
- [x] 集成测试
- [x] E2E测试
- [x] 性能测试
- [x] 测试覆盖率报告

---

## 🎯 预期成果

完成本计划后，项目将具备：

1. **生产级后端**
   - 高性能FastAPI服务
   - 完善的认证授权
   - 丰富的API文档
   - 异步任务处理

2. **现代化前端**
   - 响应式React应用
   - 实时搜索结果流式展示
   - 完善的错误处理
   - 良好的用户体验

3. **可部署架构**
   - Docker容器化
   - Docker Compose编排
   - CI/CD自动化
   - 监控告警

4. **高质量代码**
   - 全面的测试覆盖
   - 类型安全
   - 清晰的文档
   - 易于维护


