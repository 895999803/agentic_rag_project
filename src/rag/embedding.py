import torch
import os
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any
import json
import logging
import numpy as np
from src.config import EMBEDDING_MODEL, EMBEDDING_DIMENSION
from src.rag.database import Database

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'embedding.log')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

class EmbeddingService:
    def __init__(self, model_name: str = None):
        """
        初始化embedding服务
        使用SentenceTransformer模型，支持多语言
        """
        self.model_name = model_name or EMBEDDING_MODEL
        self.logger = logger
        self.logger.info(f"正在加载embedding模型: {self.model_name}")
        
        try:
            self.model = SentenceTransformer(self.model_name)
            self.logger.info("模型加载成功")
        except Exception as e:
            self.logger.error(f"模型加载失败: {e}")
            raise
        
        # 初始化数据库连接
        self.database = Database()
    
    def create_embedding(self, text: str) -> List[float]:
        """创建文本的embedding"""
        try:
            if not text or not text.strip():
                return []
            
            # 将文本转换为embedding
            embedding = self.model.encode(text, convert_to_numpy=True)
            
            # 转换为列表格式
            return embedding.tolist()
        except Exception as e:
            self.logger.error(f"创建embedding失败: {e}")
            return []
    
    def create_paper_embeddings(self, paper_data: Dict[str, Any]) -> Dict[str, Any]:
        """为论文创建embedding"""
        # 创建标题embedding
        title_embedding = self.create_embedding(paper_data.get('title', ''))
        
        # 创建摘要embedding
        abstract_embedding = self.create_embedding(paper_data.get('abstract', ''))
        
        # 创建作者embedding
        authors_embedding = self.create_embedding(paper_data.get('authors', ''))
        
        # 创建综合embedding（标题+摘要）
        combined_text = f"{paper_data.get('title', '')}. {paper_data.get('abstract', '')}"
        combined_embedding = self.create_embedding(combined_text)
        
        return {
            'title_embedding': title_embedding,
            'abstract_embedding': abstract_embedding,
            'authors_embedding': authors_embedding,
            'combined_embedding': combined_embedding
        }
    
    def save_embeddings_to_db(self, paper_id: str, embeddings: Dict[str, Any]) -> bool:
        """将embedding保存到数据库"""
        return self.database.update_paper_embeddings(paper_id, embeddings)
    
    def load_embeddings_from_db(self, paper_id: str) -> Dict[str, Any]:
        """从数据库加载embedding"""
        return self.database.get_paper_embeddings(paper_id)
    
    def calculate_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算两个向量的余弦相似度"""
        if not vec1 or not vec2:
            return 0.0
        
        # 计算点积
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        
        # 计算向量的模
        norm_a = sum(a * a for a in vec1) ** 0.5
        norm_b = sum(b * b for b in vec2) ** 0.5
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        # 计算余弦相似度
        similarity = dot_product / (norm_a * norm_b)
        return similarity
    
    def search_similar_papers(self, query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索相似的论文 - 使用数据库中的向量搜索"""
        # 创建查询的embedding
        query_embedding = self.create_embedding(query_text)
        if not query_embedding:
            return []
        
        # 使用数据库的向量搜索功能
        return self.database.search_similar_papers(query_embedding, top_k)
    
    def process_and_store_paper(self, paper_data: Dict[str, Any]) -> bool:
        """处理并存储论文及其embedding"""
        try:
            # 1. 保存论文基本信息到数据库
            success = self.database.save_paper(paper_data)
            if not success:
                self.logger.warning(f"论文已存在: {paper_data.get('paper_id')}")
                return False
            
            # 2. 创建embedding
            embeddings = self.create_paper_embeddings(paper_data)
            
            # 3. 保存embedding到数据库
            embedding_success = self.save_embeddings_to_db(paper_data.get('paper_id'), embeddings)
            
            if embedding_success:
                self.logger.info(f"论文处理完成: {paper_data.get('paper_id')}")
                return True
            else:
                self.logger.error(f"保存embedding失败: {paper_data.get('paper_id')}")
                return False
                
        except Exception as e:
            self.logger.error(f"处理论文失败: {e}")
            return False
    
    def get_all_papers(self) -> List[Dict[str, Any]]:
        """获取所有论文"""
        return self.database.load_all_papers()
    
    def search_papers(self, query: str) -> List[Dict[str, Any]]:
        """搜索论文"""
        return self.database.search_papers(query)
    
    def get_paper_by_id(self, paper_id: str) -> Dict[str, Any]:
        """根据ID获取论文"""
        return self.database.get_paper_by_id(paper_id)
