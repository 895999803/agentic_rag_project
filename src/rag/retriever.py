import json
import os
from typing import List, Dict, Any
from src.database.database import Database
from src.embedding.embedding import EmbeddingService
from src.query_expansion.query_expansion import QueryExpansion
import logging

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'retriever.log')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

class Retriever:
    def __init__(self, api_key: str = None):
        self.database = Database()
        self.embedding_service = EmbeddingService()
        self.query_expansion = QueryExpansion(api_key)
        self.logger = logger
    
    def retrieve_papers(self, query: str, user_selections: List[int] = None, top_k: int = 5) -> Dict[str, Any]:
        """检索相关论文"""
        # 1. 扩展查询
        expansion_result = self.query_expansion.expand_query(query)
        
        # 2. 根据用户选择筛选扩展查询
        selected_queries = self.query_expansion.select_expanded_queries(expansion_result, user_selections)
        
        # 3. 如果用户没有选择，使用所有扩展查询
        if not selected_queries:
            selected_queries = expansion_result.get('expanded_queries', [query])
        
        # 4. 搜索论文
        all_papers = self.embedding_service.get_all_papers()
        if not all_papers:
            return {
                'original_query': query,
                'expanded_queries': selected_queries,
                'papers': [],
                'message': '数据库中暂无论文数据，请先添加论文。'
            }
        
        # 5. 使用embedding搜索相似论文
        relevant_papers = []
        for search_query in selected_queries:
            similar_papers = self.embedding_service.search_similar_papers(search_query, top_k)
            relevant_papers.extend(similar_papers)
        
        # 去重并保持顺序
        seen_ids = set()
        unique_papers = []
        for paper in relevant_papers:
            if paper.get('paper_id') not in seen_ids:
                unique_papers.append(paper)
                seen_ids.add(paper.get('paper_id'))
        
        return {
            'original_query': query,
            'expanded_queries': selected_queries,
            'papers': unique_papers[:top_k],
            'total_found': len(unique_papers)
        }
    
    def get_paper_details(self, paper_id: str) -> Dict[str, Any]:
        """获取论文详细信息"""
        paper = self.embedding_service.get_paper_by_id(paper_id)
        if not paper:
            return {'error': '论文不存在'}
        
        # 生成摘要（如果还没有）
        if 'summary' not in paper:
            from src.generator.generator import Generator
            generator = Generator()
            summary = generator.generate_paper_summary(paper)
            paper['summary'] = summary
            
            # 保存更新后的论文信息
            self.database.save_paper(paper)
        
        return paper
    
    def add_paper_from_url(self, url: str) -> Dict[str, Any]:
        """从URL添加论文"""
        from src.document_processor.document_processor import DocumentProcessor
        
        processor = DocumentProcessor()
        paper_info = processor.extract_paper_info(url)
        
        if not paper_info:
            return {'success': False, 'message': '无法从URL提取论文信息'}
        
        # 使用新的embedding服务处理和存储论文
        success = self.embedding_service.process_and_store_paper(paper_info)
        
        if success:
            return {
                'success': True,
                'message': '论文添加成功',
                'paper_id': paper_info['paper_id'],
                'title': paper_info['title']
            }
        else:
            return {'success': False, 'message': '论文添加失败'}
    
    def search_papers_by_text(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """基于文本搜索论文"""
        # 使用embedding服务的向量搜索
        return self.embedding_service.search_similar_papers(query, top_k)
    
    def get_query_expansion_options(self, query: str) -> Dict[str, Any]:
        """获取查询扩展选项"""
        return self.query_expansion.expand_query(query)
