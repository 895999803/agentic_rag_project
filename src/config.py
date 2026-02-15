import os
from dotenv import load_dotenv

load_dotenv()

# OpenRouter API 配置
OPENROUTER_API_KEY = os.getenv("OPENAI_API_KEY")  # 使用相同的 key

# LLM 模型配置
LLM_MODEL = os.getenv("LLM_MODEL", "allenai/molmo-2-8b:free")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))

# PostgreSQL 数据库配置
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "linxiaomo")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "rag_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "papers")  # 修改表名为papers
CHUNKS_TABLE_NAME = os.getenv("CHUNKS_TABLE_NAME", "paper_chunks")

# Embedding 模型配置
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "384"))

# 日志配置
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
