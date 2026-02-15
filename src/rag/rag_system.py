import logging
import os
from typing import Dict, List, Any, Optional
from src.database.database import Database
from src.embedding.embedding import EmbeddingService
from src.query_expansion.query_expansion import QueryExpansion
from src.generator.generator import Generator

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'rag_system.log')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

class RAGSystem:
    """独立的RAG系统，可被Agent调用"""
    
    def __init__(self):
        self.database = Database()
        self.embedding_service = EmbeddingService()
        self.query_expansion = QueryExpansion()
        self.generator = Generator()
        self.logger = logger
    
    def search_and_retrieve(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """搜索并检索相关信息"""
        try:
            # 1. 扩展查询
            expansion_result = self.query_expansion.expand_query(query)
            selected_queries = self.query_expansion.select_expanded_queries(
                expansion_result, user_selections=None
            )
            
            # 2. 搜索论文
            all_papers = self.embedding_service.get_all_papers()
            if not all_papers:
                return {
                    'original_query': query,
                    'expanded_queries': selected_queries,
                    'papers': [],
                    'message': '数据库中暂无论文数据，请先添加论文。'
                }
            
            # 3. 使用embedding搜索相似论文
            relevant_papers = []
            for search_query in selected_queries:
                similar_papers = self.embedding_service.search_similar_papers(
                    search_query, top_k
                )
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
            
        except Exception as e:
            self.logger.error(f"RAG search failed: {e}")
            return {
                'original_query': query,
                'expanded_queries': [],
                'papers': [],
                'error': str(e)
            }
    
    def get_paper_details(self, paper_id: str) -> Dict[str, Any]:
        """获取论文详细信息"""
        try:
            paper = self.embedding_service.get_paper_by_id(paper_id)
            if not paper:
                return {'error': '论文不存在'}
            
            # 生成摘要（如果还没有）
            if 'summary' not in paper:
                summary = self.generator.generate_paper_summary(paper)
                paper['summary'] = summary
                
                # 保存更新后的论文信息
                self.database.save_paper(paper)
            
            return paper
            
        except Exception as e:
            self.logger.error(f"获取论文详情失败: {e}")
            return {'error': f'获取论文详情失败: {str(e)}'}
    
    def answer_question(self, question: str, paper_id: Optional[str] = None) -> Dict[str, Any]:
        """回答问题"""
        try:
            if paper_id:
                # 基于特定论文回答问题
                paper = self.get_paper_details(paper_id)
                if 'error' in paper:
                    return paper
                
                context = f"""
                论文标题：{paper.get('title', '')}
                作者：{paper.get('authors', '')}
                发布日期：{paper.get('publish_date', '')}
                类别：{', '.join(paper.get('categories', []))}
                摘要：{paper.get('abstract', '')}
                详细摘要：{paper.get('summary', '')}
                """
                
                answer = self.generator.answer_question(question, context)
                
                return {
                    'question': question,
                    'answer': answer,
                    'paper_id': paper_id,
                    'source': 'specific_paper'
                }
            else:
                # 基于检索结果回答问题
                search_result = self.search_and_retrieve(question, top_k=3)
                papers = search_result.get('papers', [])
                
                if not papers:
                    return {
                        'question': question,
                        'answer': '抱歉，没有找到相关的论文信息来回答您的问题。',
                        'source': 'no_results'
                    }
                
                # 构建上下文
                context_parts = []
                for paper in papers:
                    context_parts.append(f"""
                    论文标题：{paper.get('title', '')}
                    作者：{paper.get('authors', '')}
                    摘要：{paper.get('abstract', '')}
                    """)
                
                context = "\n\n".join(context_parts)
                
                answer = self.generator.answer_question(question, context)
                
                return {
                    'question': question,
                    'answer': answer,
                    'papers_found': len(papers),
                    'source': 'retrieved_papers'
                }
                
        except Exception as e:
            self.logger.error(f"回答问题失败: {e}")
            return {
                'question': question,
                'answer': f'回答生成失败: {str(e)}',
                'source': 'error'
            }
    
    def add_paper_from_url(self, url: str) -> Dict[str, Any]:
        """从URL添加论文"""
        try:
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
                
        except Exception as e:
            self.logger.error(f"添加论文失败: {e}")
            return {'success': False, 'message': f'添加论文失败: {str(e)}'}
    
    def get_similar_papers(self, paper_id: str, top_k: int = 5) -> Dict[str, Any]:
        """获取相似论文"""
        try:
            # 获取论文信息
            paper = self.get_paper_details(paper_id)
            if 'error' in paper:
                return paper
            
            # 搜索相似论文
            query = f"{paper.get('title', '')} {paper.get('abstract', '')}"
            similar_papers = self.embedding_service.search_similar_papers(query, top_k)
            
            return {
                'paper_id': paper_id,
                'similar_papers': similar_papers
            }
            
        except Exception as e:
            self.logger.error(f"获取相似论文失败: {e}")
            return {'error': f'获取相似论文失败: {str(e)}'}
    
    def get_query_expansion_options(self, query: str) -> Dict[str, Any]:
        """获取查询扩展选项"""
        try:
            return self.query_expansion.expand_query(query)
        except Exception as e:
            self.logger.error(f"查询扩展失败: {e}")
            return {'error': f'查询扩展失败: {str(e)}'}
