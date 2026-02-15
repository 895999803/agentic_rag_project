import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, Any, List
import logging

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'document_processor.log')

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

class DocumentProcessor:
    def __init__(self):
        self.logger = logger
    
    def extract_paper_info(self, url: str) -> Dict[str, Any]:
        """从论文URL提取信息"""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 提取标题
            title = self._extract_title(soup)
            
            # 提取作者
            authors = self._extract_authors(soup)
            
            # 提取摘要
            abstract = self._extract_abstract(soup)
            
            # 提取发布日期
            publish_date = self._extract_publish_date(soup)
            
            # 提取类别
            categories = self._extract_categories(soup)
            
            paper_info = {
                'title': title,
                'authors': authors,
                'abstract': abstract,
                'publish_date': publish_date,
                'categories': categories,
                'url': url,
                'paper_id': self._generate_paper_id(url)
            }
            
            return paper_info
            
        except Exception as e:
            self.logger.error(f"提取论文信息失败: {url}, 错误: {e}")
            return None
    
    def _extract_title(self, soup) -> str:
        """提取标题"""
        # 尝试多种可能的标题标签
        title_selectors = [
            'h1.title', 'h1', 'title', 
            '[class*="title"]', '[id*="title"]'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "未知标题"
    
    def _extract_authors(self, soup) -> str:
        """提取作者"""
        # 尝试多种可能的作者标签
        author_selectors = [
            '[class*="author"]', '[class*="author"] span',
            '[rel="author"]', '[property*="author"]'
        ]
        
        authors = []
        for selector in author_selectors:
            elements = soup.select(selector)
            for element in elements:
                author_text = element.get_text(strip=True)
                if author_text and author_text not in authors:
                    authors.append(author_text)
        
        return ", ".join(authors) if authors else "未知作者"
    
    def _extract_abstract(self, soup) -> str:
        """提取摘要"""
        # 尝试多种可能的摘要标签
        abstract_selectors = [
            '[class*="abstract"]', '[id*="abstract"]',
            '[class*="summary"]', '[id*="summary"]'
        ]
        
        for selector in abstract_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "暂无摘要"
    
    def _extract_publish_date(self, soup) -> str:
        """提取发布日期"""
        # 尝试多种可能的日期标签
        date_selectors = [
            '[class*="date"]', '[class*="time"]',
            '[property*="date"]', 'time'
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "未知日期"
    
    def _extract_categories(self, soup) -> List[str]:
        """提取类别"""
        # 尝试多种可能的类别标签
        category_selectors = [
            '[class*="category"]', '[class*="tag"]',
            '[class*="keyword"]', '[property*="category"]'
        ]
        
        categories = []
        for selector in category_selectors:
            elements = soup.select(selector)
            for element in elements:
                category_text = element.get_text(strip=True)
                if category_text and category_text not in categories:
                    categories.append(category_text)
        
        return categories
    
    def _generate_paper_id(self, url: str) -> str:
        """生成论文ID"""
        # 简单的URL哈希
        import hashlib
        return hashlib.md5(url.encode()).hexdigest()[:16]
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """处理查询，提取关键词和类别"""
        # 简单的关键词提取
        keywords = self._extract_keywords(query)
        
        # 简单的类别识别
        categories = self._identify_categories(query)
        
        return {
            'keywords': keywords,
            'categories': categories,
            'original_query': query
        }
    
    def _extract_keywords(self, query: str) -> List[str]:
        """提取关键词"""
        # 简单的关键词提取逻辑
        # 可以根据需要改进为更复杂的NLP方法
        words = re.findall(r'\b[a-zA-Z]+\b', query.lower())
        
        # 过滤常见停用词
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'to', 'of', 'in', 'for', 'on', 'at', 'by', 'with', 'from'}
        keywords = [word for word in words if len(word) > 3 and word not in stop_words]
        
        return list(set(keywords))  # 去重
    
    def _identify_categories(self, query: str) -> List[str]:
        """识别类别"""
        query_lower = query.lower()
        
        # 常见的学术类别
        category_keywords = {
            '计算机科学': ['computer', 'cs', 'algorithm', 'programming', 'software', 'ai', 'ml', 'machine learning'],
            '数学': ['math', 'mathematics', 'algebra', 'geometry', 'calculus', 'statistics'],
            '物理': ['physics', 'quantum', 'mechanics', 'relativity', 'particle'],
            '生物': ['biology', 'bio', 'genetics', 'molecular', 'cell'],
            '化学': ['chemistry', 'chemical', 'organic', 'inorganic'],
            '医学': ['medical', 'medicine', 'health', 'disease', 'clinical'],
            '工程': ['engineering', 'mechanical', 'electrical', 'civil', 'chemical engineering']
        }
        
        identified_categories = []
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                identified_categories.append(category)
        
        return identified_categories if identified_categories else ['通用']