import os
from typing import Dict, Any, List
import logging
from src.model.model import LLMModel
from src.model.prompt import get_prompt, get_system_prompt

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'generator.log')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

class Generator:
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.logger = logger
        self.model = LLMModel(api_key=api_key)
    
    def generate_paper_summary(self, paper_data: Dict[str, Any]) -> str:
        """生成论文摘要"""
        try:
            # 从yaml文件获取prompt模板
            prompt = get_prompt(
                'paper_summary',
                title=paper_data.get('title', ''),
                authors=paper_data.get('authors', ''),
                publish_date=paper_data.get('publish_date', ''),
                categories=', '.join(paper_data.get('categories', [])),
                abstract=paper_data.get('abstract', '')
            )
            
            # 从yaml文件获取系统提示词
            system_prompt = get_system_prompt('paper_analyzer')
            
            response = self.model.call_with_system_prompt(
                system_prompt=system_prompt,
                user_message=prompt
            )
            return response
        except Exception as e:
            self.logger.error(f"生成论文摘要失败: {e}")
            return "摘要生成失败，请稍后重试。"
    
    def answer_question(self, question: str, context: str) -> str:
        """回答用户问题"""
        try:
            # 从yaml文件获取prompt模板
            prompt = get_prompt(
                'question_answer',
                context=context,
                question=question
            )
            
            # 从yaml文件获取系统提示词
            system_prompt = get_system_prompt('helpful_assistant')
            
            response = self.model.call_with_system_prompt(
                system_prompt=system_prompt,
                user_message=prompt
            )
            return response
        except Exception as e:
            self.logger.error(f"回答问题失败: {e}")
            return "抱歉，回答生成失败，请稍后重试。"
    
    def answer_question_with_scoring(self, question: str, context: str, chunks: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """回答用户问题并返回评分信息"""
        
        # 1. 生成答案
        answer = self.answer_question(question, context)
        
        # 2. 计算答案与chunks的相关性分数（用于检索结果排序）
        chunk_relevance_scores = []
        if chunks:
            from src.rag.embedding import EmbeddingService
            embedding_service = EmbeddingService()
            
            answer_embedding = embedding_service.create_embedding(answer)
            
            for i, chunk in enumerate(chunks):
                chunk_embedding = chunk.get('embedding', [])
                if chunk_embedding and answer_embedding:
                    similarity = embedding_service.calculate_similarity(
                        answer_embedding, chunk_embedding
                    )
                    chunk_relevance_scores.append({
                        'chunk_index': i,
                        'chunk_id': chunk.get('chunk_id', ''),
                        'similarity': similarity,
                        'content_preview': chunk.get('content', '')[:100] + '...'
                    })
            
            # 按相似度排序
            chunk_relevance_scores.sort(key=lambda x: x['similarity'], reverse=True)
        
        # 3. 使用evaluator进行评分
        from src.rag.evaluator import evaluate_answer_quality
        
        # 准备context列表用于评估
        context_list = []
        if chunks:
            for i, chunk in enumerate(chunks[:5]):
                context_list.append(chunk.get('content', ''))
        
        evaluation_result = evaluate_answer_quality(
            question=question,
            context=context_list,
            answer=answer
        )
        
        # 4. 获取评估分数
        overall_score = evaluation_result.get('overall_score', 0)
        max_score = evaluation_result.get('max_score', 5.0)
        quality_score = overall_score / max_score if max_score > 0 else 0
        
        return {
            'answer': answer,
            'quality_score': round(quality_score, 4),
            'evaluation_result': evaluation_result,
            'chunk_scores': chunk_relevance_scores[:8],  # 返回top 8 chunks
            'total_chunks_used': len(chunk_relevance_scores)
        }
    
    def generate_recommendations(self, query_info: Dict[str, Any], similar_papers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """生成论文推荐"""
        recommendations = []
        
        for paper in similar_papers:
            # 生成推荐理由
            reason = self._generate_recommendation_reason(query_info, paper)
            
            recommendation = {
                'paper_id': paper.get('paper_id'),
                'title': paper.get('title'),
                'authors': paper.get('authors'),
                'publish_date': paper.get('publish_date'),
                'url': paper.get('url'),
                'reason': reason,
                'similarity_score': paper.get('similarity', 0)
            }
            
            recommendations.append(recommendation)
        
        # 按相似度排序
        recommendations.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        return recommendations
    
    def _generate_recommendation_reason(self, query_info: Dict[str, Any], paper: Dict[str, Any]) -> str:
        """生成推荐理由"""
        keywords = query_info.get('keywords', [])
        categories = query_info.get('categories', [])
        
        # 分析匹配度
        title_lower = paper.get('title', '').lower()
        abstract_lower = paper.get('abstract', '').lower()
        
        keyword_matches = [kw for kw in keywords if kw.lower() in title_lower or kw.lower() in abstract_lower]
        category_matches = [cat for cat in categories if cat in paper.get('categories', [])]
        
        reason_parts = []
        
        if keyword_matches:
            reason_parts.append(f"包含关键词: {', '.join(keyword_matches[:3])}")
        
        if category_matches:
            reason_parts.append(f"属于类别: {', '.join(category_matches)}")
        
        if paper.get('authors'):
            reason_parts.append(f"作者: {paper.get('authors')}")
        
        if not reason_parts:
            reason_parts.append("内容相关性高")
        
        return "；".join(reason_parts)
