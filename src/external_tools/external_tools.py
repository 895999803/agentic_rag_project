#!/usr/bin/env python3
"""
外部工具模块 - 用于处理需要外部数据的查询
"""

import requests
import json
import logging
import arxiv
from typing import Dict, List, Any, Optional
from datetime import datetime
import re
from urllib.parse import quote
from bs4 import BeautifulSoup
import fitz  # PyMuPDF
import io
import os

# 配置日志 - 使用项目根目录的logs文件夹
log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, 'external_tools.log')

# 创建外部工具专用的logger
logger = logging.getLogger('external_tools')
logger.setLevel(logging.INFO)

# 创建文件处理器
file_handler = logging.FileHandler(log_file, encoding='utf-8')
file_handler.setLevel(logging.INFO)

# 创建控制台处理器
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# 设置日志格式
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# 添加处理器到logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)

class ExternalTools:
    """外部工具类，提供各种外部数据查询功能"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        # MarianMT模型惰性初始化
        self._tokenizer = None
        self._model = None
        self._model_name = None
    
    def search_arxiv_papers(self, keyword: str, max_results: int = 5) -> Dict[str, Any]:
        """搜索arXiv论文"""
        try:
            logger.info(f"Searching arXiv for keyword: {keyword}")
            
            search = arxiv.Search(
                query=keyword,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.Relevance
            )
            
            papers = []
            for paper in search.results():
                papers.append({
                    'title': paper.title,
                    'authors': [str(author) for author in paper.authors],
                    'summary': paper.summary,
                    'published': paper.published.strftime('%Y-%m-%d'),
                    'link': paper.pdf_url,
                    'arxiv_id': paper.entry_id.split('/')[-1],
                    'category': paper.primary_category
                })
            
            return {
                'success': True,
                'source': 'arXiv',
                'keyword': keyword,
                'total_results': len(papers),
                'papers': papers,
                'timestamp': datetime.now().isoformat()
            }
                
        except Exception as e:
            logger.error(f"arXiv search failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'arXiv',
                'keyword': keyword,
                'papers': []
            }
    
    def search_web_info(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """搜索网页信息"""
        try:
            logger.info(f"Searching web for: {query}")
            
            ddg_api = f"https://api.duckduckgo.com/?q={quote(query)}&format=json&no_html=1&skip_disambig=1"
            
            response = requests.get(ddg_api, headers=self.headers, timeout=10)
            
            if response.status_code in [200, 202]:
                data = response.json()
                
                results = []
                
                if data.get('AbstractText'):
                    results.append({
                        'title': f'{query} - DuckDuckGo摘要',
                        'snippet': data['AbstractText'],
                        'url': data.get('AbstractURL', ''),
                        'source': 'DuckDuckGo'
                    })
                
                for related in data.get('RelatedTopics', [])[:max_results]:
                    if 'Text' in related and 'FirstURL' in related:
                        results.append({
                            'title': related.get('Text', '').split(' - ')[0],
                            'snippet': related['Text'],
                            'url': related['FirstURL'],
                            'source': 'DuckDuckGo Related'
                        })
                
                return {
                    'success': True,
                    'source': 'Web Search',
                    'query': query,
                    'total_results': len(results),
                    'results': results,
                    'timestamp': datetime.now().isoformat()
                }
                
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}: {response.reason}',
                    'source': 'Web Search'
                }
                
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'Web Search'
            }
    
    def search_wikipedia(self, query: str) -> Dict[str, Any]:
        """搜索Wikipedia信息"""
        try:
            logger.info(f"Searching Wikipedia for: {query}")
            
            wiki_api = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(query)}"
            
            response = requests.get(wiki_api, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                return {
                    'success': True,
                    'source': 'Wikipedia',
                    'query': query,
                    'title': data.get('title', ''),
                    'extract': data.get('extract', ''),
                    'description': data.get('description', ''),
                    'url': data.get('content_urls', {}).get('desktop', {}).get('page', ''),
                    'thumbnail': data.get('thumbnail', {}).get('source', ''),
                    'timestamp': datetime.now().isoformat()
                }
                
            elif response.status_code == 404:
                return {
                    'success': False,
                    'error': 'Wikipedia页面不存在',
                    'source': 'Wikipedia',
                    'query': query
                }
                
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}: {response.reason}',
                    'source': 'Wikipedia'
                }
                
        except Exception as e:
            logger.error(f"Wikipedia search failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'source': 'Wikipedia'
            }
    
    def get_arxiv_paper_content(self, url: str) -> str:
        """获取arXiv论文内容"""
        logger.info(f"Getting arXiv paper content from: {url}")

        try:
            if not url.endswith('.pdf'):
                if url.endswith('/'):
                    url = url[:-1]
                pdf_url = f"{url}.pdf"
            else:
                pdf_url = url

            response = requests.get(pdf_url, timeout=30)
            response.raise_for_status()

            pdf_stream = io.BytesIO(response.content)
            doc = fitz.open(stream=pdf_stream, filetype="pdf")
            text = ""
            for page in doc:
                text += page.get_text()

            logger.info(f"Successfully extracted content from arXiv paper: {len(text)} characters")
            return text

        except Exception as e:
            logger.error(f"Failed to get arXiv paper content: {e}")
            return f"获取论文内容失败: {str(e)}"

    def download_arxiv_pdf(self, url: str, filename: str = None) -> str:
        """下载arXiv论文PDF文件到本地documents文件夹"""
        logger.info(f"Downloading arXiv PDF from: {url}")
        
        try:
            if not url.endswith('.pdf'):
                if url.endswith('/'):
                    url = url[:-1]
                pdf_url = f"{url}.pdf"
            else:
                pdf_url = url

            current_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            documents_dir = os.path.join(current_dir, "documents")
            os.makedirs(documents_dir, exist_ok=True)

            if filename is None:
                arxiv_id = pdf_url.split('/')[-1].replace('.pdf', '')
                filename = f"{arxiv_id}.pdf"
            
            file_path = os.path.join(documents_dir, filename)

            if os.path.exists(file_path):
                logger.info(f"PDF file already exists: {file_path}")
                return str(file_path)

            response = requests.get(pdf_url, timeout=30)
            response.raise_for_status()

            with open(file_path, 'wb') as f:
                f.write(response.content)

            logger.info(f"Successfully downloaded PDF to: {file_path}")
            return str(file_path)

        except Exception as e:
            logger.error(f"Failed to download arXiv PDF: {e}")
            return f"下载PDF失败: {str(e)}"
    
    def translate_text_with_marianmt(self, text: str, target_lang: str = 'zh') -> str:
        """使用MarianMT模型翻译文本"""
        logger.info(f"Translating text with MarianMT, target language: {target_lang}")
        
        try:
            from transformers import MarianMTModel, MarianTokenizer
            
            if target_lang.lower() in ['zh', 'chinese']:
                model_name = "Helsinki-NLP/opus-mt-en-zh"
            elif target_lang.lower() in ['en', 'english']:
                model_name = "Helsinki-NLP/opus-mt-zh-en"
            else:
                model_name = "Helsinki-NLP/opus-mt-en-zh"
            
            if self._tokenizer is None or self._model is None or self._model_name != model_name:
                logger.info(f"Initializing MarianMT model: {model_name}")
                self._tokenizer = MarianTokenizer.from_pretrained(model_name)
                self._model = MarianMTModel.from_pretrained(model_name)
                self._model_name = model_name
            
            max_length = 512
            sentences = self._split_text_into_sentences(text)
            
            translated_sentences = []
            for sentence in sentences:
                if len(sentence.strip()) > 10:
                    inputs = self._tokenizer(sentence, return_tensors="pt", truncation=True, max_length=max_length)
                    outputs = self._model.generate(**inputs, max_length=max_length, num_beams=4, early_stopping=True)
                    translated = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
                    translated_sentences.append(translated)
            
            translated_text = ' '.join(translated_sentences)
            
            logger.info("Text translation completed")
            return translated_text
            
        except ImportError as e:
            logger.error(f"Transformers library not found: {e}")
            return "翻译失败：缺少必要的库。请安装: pip install torch transformers sentencepiece"
        except Exception as e:
            logger.error(f"Text translation failed: {e}")
            return f"翻译失败: {str(e)}"
    
    def _split_text_into_sentences(self, text: str) -> List[str]:
        """将文本分割成句子"""
        english_sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
        
        chinese_sentences = []
        for sentence in english_sentences:
            chinese_parts = re.split(r'(?<=[。！？])\s*', sentence)
            chinese_sentences.extend(chinese_parts)
        
        return [s.strip() for s in chinese_sentences if s.strip()]
    
    def summarize_paper(self, paper_content: str) -> str:
        """使用LLM总结论文"""
        logger.info("Summarizing paper content")
        
        try:
            from src.model.model import LLMModel
            from src.model.prompt import get_prompt, get_system_prompt
            
            # 限制内容长度以避免token限制
            max_content_length = 5000
            if len(paper_content) > max_content_length:
                paper_content = paper_content[:max_content_length] + "..."
            
            # 从yaml文件获取prompt模板
            prompt = get_prompt('paper_summarization', content=paper_content)
            
            # 从yaml文件获取系统提示词
            system_prompt = get_system_prompt('paper_analyzer')
            
            model = LLMModel()
            summary = model.call_with_system_prompt(
                system_prompt=system_prompt,
                user_message=prompt
            )
            
            logger.info("Paper summarization completed")
            return summary
            
        except Exception as e:
            logger.error(f"Paper summarization failed: {e}")
            return f"论文总结失败: {str(e)}"
    
    def format_search_results(self, search_results: Dict[str, Any]) -> str:
        """
        格式化搜索结果用于显示
        
        Args:
            search_results: 搜索结果字典
            
        Returns:
            str: 格式化的搜索结果字符串
        """
        if not search_results:
            return "未找到相关信息"
        
        # 检查是否成功
        success = search_results.get('success', False)
        if not success:
            error = search_results.get('error', '未知错误')
            return f"搜索失败: {error}"
        
        # 获取搜索来源
        source = search_results.get('source', 'Unknown')
        papers = search_results.get('papers', [])
        results = search_results.get('results', [])
        
        formatted_parts = []
        
        if papers:
            # 论文搜索结果
            formatted_parts.append(f"找到 {len(papers)} 篇相关论文：\n")
            for i, paper in enumerate(papers, 1):
                title = paper.get('title', '未知标题')
                authors = ', '.join(paper.get('authors', ['未知作者']))
                published = paper.get('published', '未知时间')
                link = paper.get('link', '')
                category = paper.get('category', '')
                
                formatted_parts.append(f"{i}. {title}")
                formatted_parts.append(f"   作者: {authors}")
                formatted_parts.append(f"   发表时间: {published}")
                formatted_parts.append(f"   类别: {category}")
                formatted_parts.append(f"   链接: {link}")
                formatted_parts.append("")
        
        elif results:
            # 网页搜索结果
            formatted_parts.append(f"找到 {len(results)} 条相关信息：\n")
            for i, result in enumerate(results, 1):
                title = result.get('title', '未知标题')
                snippet = result.get('snippet', '')
                url = result.get('url', '')
                result_source = result.get('source', '')
                
                formatted_parts.append(f"{i}. {title}")
                formatted_parts.append(f"   来源: {result_source}")
                if snippet:
                    formatted_parts.append(f"   摘要: {snippet[:200]}..." if len(snippet) > 200 else f"   摘要: {snippet}")
                if url:
                    formatted_parts.append(f"   链接: {url}")
                formatted_parts.append("")
        
        else:
            return "未找到相关信息"
        
        return "\n".join(formatted_parts)
