"""
LLM模型调用模块
提供统一的LLM调用接口
"""

import os
import logging
from datetime import datetime
from openai import OpenAI
from typing import List, Any, Dict, Optional
from src.config import OPENROUTER_API_KEY, LLM_MODEL, TEMPERATURE
from src.model.prompt import get_prompt, get_system_prompt


# 配置日志 - 使用工程目录的logs文件夹
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
LOG_DIR = os.path.join(PROJECT_ROOT, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'model.log')

# 创建日志记录器
model_logger = logging.getLogger('model_calls')
model_logger.setLevel(logging.INFO)

# 创建文件处理器
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)

# 创建控制台处理器
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# 设置日志格式
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# 添加处理器
model_logger.addHandler(file_handler)
model_logger.addHandler(console_handler)


class LLMModel:
    """LLM模型调用类"""
    
    def __init__(self, api_key: str = None, temperature: float = None):
        """
        初始化LLM模型
        
        Args:
            api_key: API密钥，如果为None则使用环境变量中的OPENROUTER_API_KEY
            temperature: 温度参数，控制生成随机性，默认为None（使用配置中的TEMPERATURE）
        """
        self.api_key = api_key or OPENROUTER_API_KEY
        self.temperature = temperature if temperature is not None else TEMPERATURE
        self.client = None
    
    def _get_client(self) -> OpenAI:
        """获取OpenAI客户端"""
        if self.client is None:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://openrouter.ai/api/v1"
            )
        return self.client
    
    def _log_call(self, messages: List[Dict[str, str]], temperature: float = None):
        """记录LLM调用日志"""
        try:
            timestamp = datetime.now().isoformat()
            
            # 格式化消息用于日志记录
            formatted_messages = []
            for msg in messages:
                role = msg.get('role', 'unknown')
                content = msg.get('content', '')
                # 截取过长内容
                if len(content) > 500:
                    content = content[:500] + '...'
                formatted_messages.append(f"[{role}]: {content}")
            
            messages_str = '\n'.join(formatted_messages)
            
            model_logger.info(f"LLM调用记录")
            model_logger.info(f"时间戳: {timestamp}")
            model_logger.info(f"Temperature: {temperature if temperature is not None else self.temperature}")
            model_logger.info(f"消息内容:\n{messages_str}")
            model_logger.info("-" * 50)
            
        except Exception as e:
            model_logger.error(f"记录日志失败: {e}")
    
    def call(self, messages: List[Dict[str, str]], temperature: float = None) -> str:
        """
        调用LLM模型
        
        Args:
            messages: 消息列表，格式为[{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]
            temperature: 温度参数，如果为None则使用初始化时的temperature
            
        Returns:
            str: LLM生成的响应文本
        """
        # 记录调用日志
        self._log_call(messages, temperature)
        
        try:
            client = self._get_client()
            temp = temperature if temperature is not None else self.temperature
            
            response = client.chat.completions.create(
                model=LLM_MODEL,
                messages=messages,
                temperature=temp
            )
            
            result = response.choices[0].message.content.strip()
            
            model_logger.info(f"LLM调用成功，响应长度: {len(result)} 字符")
            model_logger.info("=" * 50)
            
            return result
            
        except Exception as e:
            model_logger.error(f"LLM调用失败: {str(e)}")
            raise Exception(f"LLM调用失败: {str(e)}")
    
    def call_with_prompt(self, system_prompt_key: str, user_prompt_key: str, 
                         system_args: Dict[str, Any] = None, 
                         user_args: Dict[str, Any] = None,
                         temperature: float = None) -> str:
        """
        使用prompt管理器中的提示词调用LLM
        
        Args:
            system_prompt_key: 系统提示词key（对应yaml文件中的类型）
            user_prompt_key: 用户提示词key（对应yaml文件中的类型）
            system_args: 系统提示词格式化参数
            user_args: 用户提示词格式化参数
            temperature: 温度参数
            
        Returns:
            str: LLM生成的响应文本
        """
        system_prompt = get_system_prompt(system_prompt_key)
        user_prompt = get_prompt(user_prompt_key, **(user_args or {}))
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if user_prompt:
            messages.append({"role": "user", "content": user_prompt})
        
        model_logger.info(f"调用类型: call_with_prompt")
        model_logger.info(f"System Prompt Key: {system_prompt_key}")
        model_logger.info(f"User Prompt Key: {user_prompt_key}")
        
        return self.call(messages, temperature)
    
    def call_with_system_prompt(self, system_prompt: str, user_message: str, temperature: float = None) -> str:
        """
        使用系统提示和用户消息调用LLM
        
        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            temperature: 温度参数
            
        Returns:
            str: LLM生成的响应文本
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        model_logger.info("调用类型: call_with_system_prompt")
        
        return self.call(messages, temperature)


# 便捷函数
def llm_call(messages: List[Dict[str, str]], temperature: float = None) -> str:
    """
    便捷的LLM调用函数
    
    Args:
        messages: 消息列表
        temperature: 温度参数
        
    Returns:
        str: LLM生成的响应文本
    """
    model = LLMModel(temperature=temperature)
    return model.call(messages, temperature)


def llm_call_with_prompt(system_prompt_key: str, user_prompt_key: str, 
                          system_args: Dict[str, Any] = None, 
                          user_args: Dict[str, Any] = None,
                          temperature: float = None) -> str:
    """
    使用prompt管理器便捷调用LLM
    
    Args:
        system_prompt_key: 系统提示词key
        user_prompt_key: 用户提示词key
        system_args: 系统提示词格式化参数
        user_args: 用户提示词格式化参数
        temperature: 温度参数
        
    Returns:
        str: LLM生成的响应文本
    """
    model = LLMModel(temperature=temperature)
    return model.call_with_prompt(system_prompt_key, user_prompt_key, system_args, user_args, temperature)
