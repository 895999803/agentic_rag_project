import os
from typing import Dict, List, Any
import logging
from src.model.model import LLMModel
from src.model.prompt import get_prompt, get_system_prompt

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'query_expansion.log')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

class QueryExpansion:
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.logger = logger
        self.model = LLMModel(api_key=api_key)
    
    def expand_query(self, original_query: str) -> Dict[str, Any]:
        """扩展查询，生成多个相关的查询变体"""
        try:
            # 从yaml文件获取prompt模板
            prompt = get_prompt('query_expansion', original_query=original_query)
            
            # 从yaml文件获取系统提示词
            system_prompt = get_system_prompt('search_expert')
            
            response_text = self.model.call_with_system_prompt(
                system_prompt=system_prompt,
                user_message=prompt
            )
            
            # 尝试解析JSON响应
            response_text = response_text.strip()
            
            # 如果响应已经是JSON格式，直接解析
            if response_text.startswith('{'):
                import json
                return json.loads(response_text)
            else:
                # 如果不是JSON格式，手动构建结构
                return self._parse_expansion_response(response_text)
                
        except Exception as e:
            self.logger.error(f"查询扩展失败: {e}")
            return self._fallback_expansion(original_query)
    
    def _parse_expansion_response(self, response_text: str) -> Dict[str, Any]:
        """解析扩展查询响应"""
        lines = response_text.split('\n')
        
        expanded_queries = []
        keywords = []
        categories = []
        
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if '扩展查询' in line or '查询变体' in line:
                current_section = 'queries'
            elif '关键词' in line:
                current_section = 'keywords'
            elif '类别' in line or '领域' in line:
                current_section = 'categories'
            elif current_section == 'queries' and line.startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.')):
                query = line.split('.', 1)[1].strip()
                expanded_queries.append(query)
            elif current_section == 'keywords' and '：' in line:
                kw_part = line.split('：', 1)[1].strip()
                keywords.extend([kw.strip() for kw in kw_part.split('，')])
            elif current_section == 'categories' and '：' in line:
                cat_part = line.split('：', 1)[1].strip()
                categories.extend([cat.strip() for cat in cat_part.split('，')])
        
        return {
            'original_query': '',
            'expanded_queries': expanded_queries[:8],  # 限制最多8个
            'suggested_keywords': list(set(keywords)),
            'search_categories': list(set(categories))
        }
    
    def _fallback_expansion(self, original_query: str) -> Dict[str, Any]:
        """备用的查询扩展方法"""
        # 简单的关键词扩展
        keywords = self._extract_keywords(original_query)
        
        # 生成扩展查询
        expanded_queries = []
        
        # 添加更具体的查询
        for keyword in keywords[:3]:
            expanded_queries.append(f"{original_query} {keyword}")
            expanded_queries.append(f"{keyword} {original_query}")
        
        # 添加更广泛的查询
        expanded_queries.append(f"与 {original_query} 相关的研究")
        expanded_queries.append(f"{original_query} 的最新进展")
        expanded_queries.append(f"{original_query} 的应用领域")
        
        return {
            'original_query': original_query,
            'expanded_queries': list(set(expanded_queries)),
            'suggested_keywords': keywords,
            'search_categories': self._identify_categories(original_query)
        }
    
    def _extract_keywords(self, query: str) -> List[str]:
        """提取关键词"""
        import re
        words = re.findall(r'\b[a-zA-Z]+\b', query.lower())
        
        # 过滤常见停用词
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'to', 'of', 'in', 'for', 'on', 'at', 'by', 'with', 'from', 'and', 'or', 'but'}
        keywords = [word for word in words if len(word) > 3 and word not in stop_words]
        
        return list(set(keywords))  # 去重
    
    def _identify_categories(self, query: str) -> List[str]:
        """识别类别"""
        query_lower = query.lower()
        
        # 常见的学术类别
        category_keywords = {
            '计算机科学': ['computer', 'cs', 'algorithm', 'programming', 'software', 'ai', 'ml', 'machine learning', 'artificial intelligence'],
            '数学': ['math', 'mathematics', 'algebra', 'geometry', 'calculus', 'statistics', 'probability'],
            '物理': ['physics', 'quantum', 'mechanics', 'relativity', 'particle', 'atomic', 'nuclear'],
            '生物': ['biology', 'bio', 'genetics', 'molecular', 'cell', 'genetic', 'biological'],
            '化学': ['chemistry', 'chemical', 'organic', 'inorganic', 'molecule', 'reaction'],
            '医学': ['medical', 'medicine', 'health', 'disease', 'clinical', 'treatment', 'diagnosis'],
            '工程': ['engineering', 'mechanical', 'electrical', 'civil', 'chemical engineering', 'structural'],
            '环境科学': ['environmental', 'ecology', 'climate', 'sustainability', 'environment'],
            '经济学': ['economics', 'economic', 'finance', 'market', 'trade', 'investment'],
            '心理学': ['psychology', 'psychological', 'behavior', 'cognitive', 'mental']
        }
        
        identified_categories = []
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                identified_categories.append(category)
        
        return identified_categories if identified_categories else ['通用']
    
    def select_expanded_queries(self, expansion_result: Dict[str, Any], user_selections: List[int] = None) -> List[str]:
        """根据用户选择筛选扩展查询"""
        expanded_queries = expansion_result.get('expanded_queries', [])
        
        if not user_selections or not expanded_queries:
            return expanded_queries
        
        # 确保选择的索引有效
        valid_selections = [i for i in user_selections if 0 <= i < len(expanded_queries)]
        
        if not valid_selections:
            return expanded_queries[:3]  # 默认返回前3个
        
        # 返回用户选择的查询
        return [expanded_queries[i] for i in valid_selections]
