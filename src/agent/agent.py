import logging
import json
from typing import Dict, Any, List, Optional
from enum import Enum
from datetime import datetime
from src.config import OPENROUTER_API_KEY
from src.model.model import LLMModel
from src.model.prompt import get_prompt, get_system_prompt

class AgentState(str, Enum):
    """Agent状态枚举"""
    INIT = "INIT"
    ANALYZE_QUERY = "ANALYZE_QUERY"
    DECIDE_ACTION = "DECIDE_ACTION"
    USE_RAG = "USE_RAG"
    GENERATE_RESPONSE = "GENERATE_RESPONSE"
    DONE = "DONE"
    FAILED = "FAILED"

class AgentAction(str, Enum):
    """Agent可执行的动作"""
    USE_RAG = "USE_RAG"
    DIRECT_RESPONSE = "DIRECT_RESPONSE"
    NEED_MORE_INFO = "NEED_MORE_INFO"

class Agent:
    """智能Agent，负责分析查询并决定是否使用RAG系统"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or OPENROUTER_API_KEY
        if not self.api_key:
            pass  # 跳过API key检查
        
        self.state = AgentState.INIT
        self.context = {
            "original_query": "",
            "query_analysis": {},
            "action": None,
            "rag_result": None,
            "final_response": None,
            "retry_count": 0
        }
        self.max_retries = 3
        
        # 配置日志记录到文件
        self.logger = logging.getLogger(__name__)
        if not self.logger.handlers:
            # 创建文件处理器，将日志保存到项目根目录的logs文件夹
            import os
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            LOG_DIR = os.path.join(project_root, 'logs')
            os.makedirs(LOG_DIR, exist_ok=True)
            LOG_FILE = os.path.join(LOG_DIR, 'agent.log')
            
            file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
            file_handler.setLevel(logging.INFO)
            
            # 创建日志格式
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            
            # 添加处理器到logger
            self.logger.addHandler(file_handler)
            self.logger.setLevel(logging.INFO)
        
        # 初始化LLMModel用于统一调用LLM
        if self.api_key:
            self.model = LLMModel(api_key=self.api_key)
        else:
            self.model = None
    
    def get_result(self) -> Dict[str, Any]:
        """获取Agent执行结果"""
        return {
            "state": self.state.value,
            "action": self.context.get("action"),
            "response": self.context.get("final_response"),
            "rag_used": self.context.get("rag_result") is not None,
            "retry_count": self.context.get("retry_count")
        }
    
    def log(self, message: str):
        """记录日志"""
        self.logger.info(f"[{self.state.value}] {message}")
    
    def run(self, query: str) -> Dict[str, Any]:
        """运行Agent处理查询"""
        self.context["original_query"] = query
        self.state = AgentState.ANALYZE_QUERY
        
        while self.state not in (AgentState.DONE, AgentState.FAILED):
            try:
                if self.state == AgentState.ANALYZE_QUERY:
                    self._analyze_query()
                elif self.state == AgentState.DECIDE_ACTION:
                    self._decide_action()
                elif self.state == AgentState.USE_RAG:
                    self._use_rag()
                elif self.state == AgentState.GENERATE_RESPONSE:
                    self._generate_response()
            except Exception as e:
                self._handle_failure(e)
        
        self.log("Agent execution completed")
        return self.get_result()
    
    def _analyze_query(self):
        """分析查询，提取关键信息"""
        self.log(f"Analyzing query: {self.context['original_query']}")
        
        if not self.model:
            # 如果没有model，使用简单的分析
            self.context["query_analysis"] = {
                "query_type": "general",
                "keywords": [],
                "intent": "unknown",
                "complexity": "medium",
                "needs_external_data": False,
                "domain": "general"
            }
            self.state = AgentState.DECIDE_ACTION
            return
        
        # 从yaml文件获取prompt
        prompt = get_prompt('query_analysis', original_query=self.context['original_query'])
        
        try:
            # 通过model调用LLM
            analysis_text = self.model.call_with_system_prompt(
                system_prompt=get_system_prompt('query_analysis_expert'),
                user_message=prompt
            )
            
            self.log(f"Query analysis text: {analysis_text}")
            self.context["query_analysis"] = self._parse_json_response(analysis_text)
            self.log(f"Query analysis: {self.context['query_analysis']}")
            
            self.state = AgentState.DECIDE_ACTION
            
        except Exception as e:
            self.logger.error(f"Query analysis failed: {e}")
            self.context["query_analysis"] = {
                "query_type": "unknown",
                "keywords": [],
                "intent": "unknown",
                "complexity": "medium",
                "needs_external_data": False,
                "domain": "general"
            }
            self.state = AgentState.DECIDE_ACTION
    
    def _decide_action(self):
        """决定执行什么动作"""
        self.log("Deciding action based on query analysis")
        
        analysis = self.context["query_analysis"]
        query_type = analysis.get("query_type", "general")
        keywords = analysis.get("keywords", [])
        intent = analysis.get("intent", "")
        domain = analysis.get("domain", "general")
        needs_external_data = analysis.get("needs_external_data", False)
        
        # 使用LLM进行智能决策
        if not self.model:
            # 如果没有model，使用简单的决策逻辑
            if needs_external_data or query_type in ["学术研究", "技术问题", "research", "technical"]:
                self.context["action"] = AgentAction.USE_RAG
                self.context["used_tool"] = False
                self.context["tool_name"] = None
                self.log("Decision: Use RAG system (no model, external data needed)")
            else:
                self.context["action"] = AgentAction.DIRECT_RESPONSE
                self.context["used_tool"] = False
                self.context["tool_name"] = None
                self.log("Decision: Direct response (no external data needed)")
            self.state = AgentState.GENERATE_RESPONSE
            return
        
        # 获取决策prompt
        prompt = get_prompt(
            'decision',
            original_query=self.context['original_query'],
            query_type=query_type,
            intent=intent,
            keywords=', '.join(keywords),
            domain=domain,
            complexity=analysis.get('complexity', 'medium'),
            needs_external_data=str(needs_external_data)
        )
        
        try:
            # 通过model调用LLM
            decision_text = self.model.call_with_system_prompt(
                system_prompt=get_system_prompt('decision_expert'),
                user_message=prompt
            )

            # 将模型返回的decision写入日志
            self.log(f"LLM decision text: {decision_text}")
            
            decision = self._parse_json_response(decision_text)
            
            # 将模型返回的decision写入日志
            self.log(f"LLM decision: {decision}")
            
            if decision.get("use_tool", False):
                tool_name = decision.get("tool_name", "web")
                if "rag" in tool_name.lower():
                    self.context["action"] = AgentAction.USE_RAG
                    self.context["used_tool"] = False
                    self.context["tool_name"] = None
                    self.log(f"Decision: Use RAG system with reason: {decision.get('reason', '')}")
                else:
                    self.context["action"] = AgentAction.NEED_MORE_INFO
                    self.context["used_tool"] = True
                    self.context["tool_name"] = tool_name
                    self.context["tool_params"] = decision.get("tool_params", {})
                    self.log(f"Decision: Use tool {tool_name} with params {self.context['tool_params']}")
            else:
                self.context["action"] = AgentAction.DIRECT_RESPONSE
                self.context["used_tool"] = False
                self.context["tool_name"] = None
                self.log("Decision: Direct response")
                
        except Exception as e:
            self.logger.error(f"LLM decision failed: {e}")
            # 降级到简单决策逻辑
            if needs_external_data or query_type in ["学术研究", "技术问题", "research", "technical"]:
                self.context["action"] = AgentAction.USE_RAG
                self.context["used_tool"] = False
                self.context["tool_name"] = None
                self.log("Decision: Use RAG system (fallback)")
            else:
                self.context["action"] = AgentAction.DIRECT_RESPONSE
                self.context["used_tool"] = False
                self.context["tool_name"] = None
                self.log("Decision: Direct response (fallback)")
        
        # 根据决策跳转到相应状态
        self.state = AgentState.GENERATE_RESPONSE
    
    
    def _use_rag(self):
        """使用RAG系统检索和生成回答"""
        self.log("Using RAG system")
        
        try:
            # 导入RAG系统
            from src.rag.rag_system import RAGSystem
            
            # 初始化RAG系统
            rag_system = RAGSystem()
            
            # 使用RAG系统检索相关信息
            query = self.context["original_query"]
            rag_result = rag_system.search_and_retrieve(query, top_k=5)
            
            # 保存RAG结果到上下文
            self.context["rag_result"] = rag_result
            
            self.log(f"RAG search completed with {len(rag_result.get('papers', []))} papers found")
            
            # 跳转到生成响应状态
            self.state = AgentState.GENERATE_RESPONSE
            
        except Exception as e:
            self.logger.error(f"RAG system failed: {e}")
            # 降级到外部工具搜索
            self.context["action"] = AgentAction.NEED_MORE_INFO
            self.context["tool_name"] = "web"
            self.context["tool_params"] = {
                "query": self.context["original_query"],
                "max_results": 5
            }
            self.log(f"RAG failed, falling back to external tools: {e}")
            self.state = AgentState.GENERATE_RESPONSE
    
    def _generate_response(self):
        """生成最终响应"""
        self.log("Generating final response")
        
        action = self.context["action"]
        analysis = self.context["query_analysis"]
        
        if action == AgentAction.DIRECT_RESPONSE:
            # 直接生成响应
            response = self._generate_direct_response(analysis)
        elif action == AgentAction.USE_RAG:
            # 使用RAG系统的结果生成响应
            response = self._generate_rag_response(analysis)
        else:
            # 需要外部帮助 - 调用外部工具
            response = self._generate_external_help_response(analysis)
        
        self.context["final_response"] = response
        self.state = AgentState.DONE
    
    
    def _generate_direct_response(self, analysis: Dict[str, Any]) -> str:
        """直接生成响应"""
        if not self.model:
            # 如果没有model，使用简单的响应
            return f"基于查询分析，这是一个 {analysis.get('complexity', 'medium')} 复杂度的问题。由于系统限制，无法生成详细回答。"
        
        # 从yaml文件获取prompt
        prompt = get_prompt(
            'direct_response',
            original_query=self.context['original_query'],
            query_type=analysis.get('query_type', 'unknown'),
            intent=analysis.get('intent', 'unknown'),
            complexity=analysis.get('complexity', 'medium'),
            domain=analysis.get('domain', 'general')
        )
        
        try:
            # 通过model调用LLM
            response_text = self.model.call_with_system_prompt(
                system_prompt=get_system_prompt('helpful_assistant'),
                user_message=prompt
            )
            return response_text
            
        except Exception as e:
            self.logger.error(f"Direct response generation failed: {e}")
            return "抱歉，回答生成失败。请稍后重试。"
    
    def _generate_rag_response(self, analysis: Dict[str, Any]) -> str:
        """生成RAG系统响应"""
        try:
            # 从上下文中获取RAG结果
            rag_result = self.context.get("rag_result", {})
            
            # 检查是否有检索到的论文
            papers = rag_result.get("papers", [])
            original_query = rag_result.get("original_query", self.context["original_query"])
            
            if not papers:
                return f"""
我理解您的查询意图是：{analysis.get('intent', 'unknown')}。

很抱歉，我在本地知识库中没有找到与"{original_query}"相关的论文信息。

建议您：
1. 尝试使用更具体的关键词
2. 或者我可以为您搜索外部资源获取相关信息
3. 如果您有其他问题，我很乐意为您提供帮助
"""
            
            # 构建响应内容
            response_parts = [
                f"我理解您的查询意图是：{analysis.get('intent', 'unknown')}。",
                "",
                f'基于您的查询"{original_query}"，我从本地知识库中检索到了 {len(papers)} 篇相关论文：',
                ""
            ]
            
            # 添加检索到的论文信息
            for i, paper in enumerate(papers, 1):
                response_parts.extend([
                    f"📚 {i}. {paper.get('title', '未知标题')}",
                    f"   作者: {paper.get('authors', '未知作者')}",
                    f"   发表时间: {paper.get('publish_date', '未知时间')}",
                    f"   类别: {', '.join(paper.get('categories', []))}",
                    ""
                ])
            
            response_parts.extend([
                "如果您想了解某篇论文的详细内容，我可以为您生成摘要或回答相关问题。",
                "",
                "如果您有其他问题或需要更多信息，请随时告诉我！"
            ])
            
            response = "\n".join(response_parts)
            
            self.log(f"RAG response generated with {len(papers)} papers")
            return response
            
        except Exception as e:
            self.logger.error(f"RAG response generation failed: {e}")
            return f"""
我理解您的查询意图是：{analysis.get('intent', 'unknown')}。

很抱歉，我在处理检索结果时遇到了一些技术问题：{str(e)}

建议您：
1. 稍后重试
2. 或者我可以为您搜索外部资源获取相关信息
3. 如果您有其他问题，我很乐意为您提供帮助
"""

    def _generate_external_help_response(self, analysis: Dict[str, Any]) -> str:
        """生成外部帮助响应"""
        try:
            # 导入外部工具
            from src.external_tools.external_tools import ExternalTools
            
            # 初始化外部工具
            external_tools = ExternalTools()
            
            # 从Agent上下文中获取工具选择和参数
            tool_choice = self.context.get("tool_name", "web")
            tool_params = self.context.get("tool_params", {})
            
            # 执行搜索
            search_results = self._execute_tool_search(external_tools, tool_choice, tool_params)
            
            # 将搜索结果存储到上下文中，供UI使用
            self.context["search_results"] = search_results
            
            self.log(f"External tool: {tool_choice}, Search Results: {search_results}")
            
            # 格式化搜索结果
            formatted_results = external_tools.format_search_results(search_results)
            
            # 生成响应 - 直接提供答案，而不是建议
            response = f"""
我理解您的查询意图是：{analysis.get('intent', 'unknown')}。

根据您的查询类型，我选择了最适合的搜索工具，并为您找到了以下相关信息：

{formatted_results}

如果您有其他问题或需要更多信息，请随时告诉我！
"""
            
            self.log(f"External search completed using tool: {tool_choice}")
            return response
            
        except Exception as e:
            self.logger.error(f"External search failed: {e}")
            return f"""
我理解您的查询意图是：{analysis.get('intent', 'unknown')}。

很抱歉，我在尝试为您搜索相关信息时遇到了一些技术问题：{str(e)}

建议您：
1. 稍后重试
2. 或者直接访问相关专业网站获取信息
3. 如果您有其他问题，我很乐意为您提供帮助
"""

    def _execute_tool_search(self, external_tools: 'ExternalTools', tool_choice: str, tool_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行外部工具搜索
        
        Args:
            external_tools: 外部工具实例
            tool_choice: 工具选择 (arxiv/wikipedia/web)
            tool_params: 工具参数
            
        Returns:
            Dict: 搜索结果
        """
        self.log(f"Executing tool search: {tool_choice} with params {tool_params}")
        
        try:
            if "arxiv" in tool_choice.lower():
                # arXiv搜索 - 支持中英双语查询
                keyword = tool_params.get("keyword", "")
                max_results = tool_params.get("max_results", 5)
                
                if not keyword:
                    return {"error": "arXiv搜索需要关键词参数"}
                
                # 尝试中文查询
                chinese_result = external_tools.search_arxiv_papers(keyword, max_results)
                
                # 检查中文查询是否成功
                if chinese_result.get("success", False) and chinese_result.get("papers"):
                    self.log(f"arXiv搜索成功，使用中文关键词: {keyword}")
                    return chinese_result
                else:
                    # 中文查询失败，尝试英文查询
                    english_keyword = self._translate_to_english(keyword)
                    english_result = external_tools.search_arxiv_papers(english_keyword, max_results)
                    
                    if english_result.get("success", False) and english_result.get("papers"):
                        self.log(f"arXiv搜索成功，使用英文关键词: {english_keyword}")
                        return english_result
                    else:
                        # 记录查询失败到日志
                        self.logger.warning(f"arXiv搜索失败，中文关键词: {keyword}, 英文关键词: {english_keyword}")
                        
                        # 返回失败状态
                        return {
                            "success": False,
                            "query": keyword,
                            "chinese_keyword": keyword,
                            "english_keyword": english_keyword,
                            "error": "中英文关键词均未找到相关论文",
                            "papers": []
                        }
                
            elif "wikipedia" in tool_choice.lower():
                # Wikipedia搜索
                query = tool_params.get("query", "")
                
                if not query:
                    return {"error": "Wikipedia搜索需要查询参数"}
                
                return external_tools.search_wikipedia(query)
                
            elif "web" in tool_choice.lower():
                # Web搜索
                query = tool_params.get("query", "")
                max_results = tool_params.get("max_results", 5)
                
                if not query:
                    return {"error": "Web搜索需要查询参数"}
                
                return external_tools.search_web_info(query, max_results)
                
            else:
                return {"error": f"未知的工具类型: {tool_choice}"}
                
        except Exception as e:
            self.logger.error(f"Tool execution failed: {e}")
            return {"error": f"工具执行失败: {str(e)}"}
    
    def _translate_to_english(self, chinese_text: str) -> str:
        """
        简单的中英文翻译，用于arXiv搜索
        
        Args:
            chinese_text: 中文文本
            
        Returns:
            str: 英文翻译
        """
        # 简单的翻译映射表
        translation_map = {
            "机器学习": "machine learning",
            "深度学习": "deep learning",
            "自然语言处理": "natural language processing",
            "计算机视觉": "computer vision",
            "人工智能": "artificial intelligence",
            "神经网络": "neural networks",
            "数据挖掘": "data mining",
            "算法": "algorithm",
            "模型": "model",
            "训练": "training",
            "预测": "prediction",
            "分类": "classification",
            "回归": "regression",
            "聚类": "clustering",
            "优化": "optimization",
            "大数据": "big data",
            "云计算": "cloud computing",
            "区块链": "blockchain",
            "物联网": "internet of things",
            "网络安全": "cyber security",
            "数据库": "database",
            "软件工程": "software engineering",
            "操作系统": "operating system",
            "计算机网络": "computer network",
            "编程语言": "programming language",
            "数据结构": "data structure",
            "算法设计": "algorithm design",
            # "人工智能": "AI",
            # "机器学习": "ML",
            # "深度学习": "DL",
            # "自然语言处理": "NLP",
            # "计算机视觉": "CV"
        }
        
        # 简单的翻译逻辑
        english_text = chinese_text
        for chinese, english in translation_map.items():
            english_text = english_text.replace(chinese, english)
        
        # 如果翻译后还是中文，尝试使用拼音（简化处理）
        if self._contains_chinese(english_text):
            import pypinyin
            english_text = ''.join([pypinyin.lazy_pinyin(char)[0] for char in chinese_text if char.strip()])
            english_text = english_text.replace(' ', '_')
        
        return english_text
    
    def _contains_chinese(self, text: str) -> bool:
        """
        检查文本是否包含中文字符
        
        Args:
            text: 待检查文本
            
        Returns:
            bool: 是否包含中文
        """
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                return True
        return False

    def _extract_clean_keyword(self, keywords: List[str], intent: str) -> str:
        """
        从关键词列表和意图中提取干净的搜索关键词
        
        Args:
            keywords: 关键词列表
            intent: 用户意图
            
        Returns:
            str: 清理后的搜索关键词
        """
        # 合并关键词和意图
        all_terms = keywords + [intent] if intent else keywords
        
        # 清理关键词 - 移除无关词汇
        stop_words = {
            "论文", "文章", "研究", "分析", "总结", "介绍", "概述", "说明",
            "paper", "article", "research", "analysis", "summary", "introduction", 
            "overview", "explanation", "the", "a", "an", "of", "in", "to", "for", 
            "with", "on", "from", "by", "about", "into", "through"
        }
        
        # 过滤和清理关键词
        cleaned_keywords = []
        for term in all_terms:
            if not term or term.lower() in stop_words:
                continue
            
            # 移除标点符号
            cleaned_term = ''.join(c for c in term if c.isalnum() or c.isspace())
            cleaned_term = cleaned_term.strip()
            
            if cleaned_term and len(cleaned_term) > 2:  # 过滤太短的词
                cleaned_keywords.append(cleaned_term)
        
        # 返回最相关的关键词
        if cleaned_keywords:
            return " ".join(cleaned_keywords[:3])  # 最多使用3个关键词
        else:
            # 如果没有有效关键词，返回意图
            return intent if intent else "general search"
    
    def _handle_failure(self, error: Exception):
        """处理失败情况"""
        self.context["retry_count"] += 1
        self.log(f"Error: {error}, retry={self.context['retry_count']}")
        
        if self.context["retry_count"] >= self.max_retries:
            self.state = AgentState.FAILED
            self.log("Max retries reached, giving up")
            self.context["final_response"] = "抱歉，系统遇到了一些问题，无法处理您的查询。请稍后重试。"
    
    def _parse_json_response(self, response_text: str) -> Dict[str, Any]:
        """解析JSON响应"""
        try:
            # 尝试直接解析JSON
            if response_text.startswith('{'):
                return json.loads(response_text)
            
            # 如果不是JSON格式，尝试提取JSON部分
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            
            # 如果都失败，返回默认结构
            return {
                "query_type": "unknown",
                "keywords": [],
                "intent": "unknown",
                "complexity": "medium",
                "needs_external_data": False,
                "domain": "general"
            }
        except Exception as e:
            self.logger.error(f"JSON parsing failed: {e}")
            return {
                "query_type": "unknown",
                "keywords": [],
                "intent": "unknown",
                "complexity": "medium",
                "needs_external_data": False,
                "domain": "general"
            }
    
    def _choose_tool_and_extract_params(self, analysis: Dict[str, Any]) -> tuple:
        """
        智能选择工具并提取参数
        
        Args:
            analysis: 查询分析结果
            
        Returns:
            tuple: (tool_choice, tool_params)
        """
        query_type = analysis.get("query_type", "general")
        keywords = analysis.get("keywords", [])
        domain = analysis.get("domain", "general")
        
        # 智能工具选择逻辑
        if query_type in ["学术研究", "学术研究", "技术问题", "technical problem"] or domain in ["计算机科学", "computer science", "数学", "mathematics", "物理", "physics"]:
            # 学术类查询优先使用arXiv
            tool_choice = "arxiv"
            # 提取关键词作为搜索参数，去除"论文"等无关词汇
            keyword = self._extract_clean_keyword(keywords, analysis.get("intent", ""))
            tool_params = {
                "keyword": keyword,
                "max_results": 5
            }
        elif query_type in ["一般知识", "general knowledge", "概念解释", "concept explanation"]:
            # 知识类查询使用Wikipedia
            tool_choice = "wikipedia"
            keyword = self._extract_clean_keyword(keywords, analysis.get("intent", ""))
            tool_params = {
                "query": keyword
            }
        else:
            # 其他查询使用Web搜索
            tool_choice = "web"
            keyword = self._extract_clean_keyword(keywords, analysis.get("intent", ""))
            tool_params = {
                "query": keyword,
                "max_results": 5
            }
        
        self.log(f"Tool choice: {tool_choice}, params: {tool_params}")
        return tool_choice, tool_params
    
    
    
