"""
Model module - LLM model call interface
"""

from src.model.model import LLMModel, llm_call, llm_call_with_prompt
from src.model.prompt import PromptManager, get_prompt_manager, get_prompt, get_system_prompt

__all__ = [
    'LLMModel', 
    'llm_call', 
    'llm_call_with_prompt',
    'PromptManager',
    'get_prompt_manager',
    'get_prompt',
    'get_system_prompt'
]
