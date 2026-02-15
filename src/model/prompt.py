"""
Prompt管理模块
用于从yaml文件中加载和解析prompt模板

统一格式规范：
- prompt文件必须包含 'template' 字段
- system_prompt文件必须直接包含提示词文本
- 同一个 key 不能在多个文件中重复定义
"""

import os
import yaml
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from enum import Enum


class PromptType(str, Enum):
    """Prompt类型枚举"""
    USER_PROMPT = "user_prompt"
    SYSTEM_PROMPT = "system_prompt"


@dataclass
class PromptInfo:
    """Prompt信息"""
    key: str
    source_file: str
    prompt_type: PromptType
    has_template: bool
    template_variables: List[str]


class PromptManager:
    """Prompt管理类，用于加载和解析yaml文件中的prompt模板"""
    
    def __init__(self):
        self.prompts: Dict[str, Dict[str, Any]] = {}
        self.system_prompts: Dict[str, str] = {}
        self.prompt_sources: Dict[str, str] = {}  # 记录每个prompt的来源文件
        self.system_prompt_sources: Dict[str, str] = {}
        self._load_all_prompts()
    
    def _get_prompt_dir(self) -> str:
        """获取prompt文件夹路径"""
        current_dir = os.path.dirname(__file__)
        return os.path.join(current_dir, 'prompt')
    
    def _validate_prompt_format(self, key: str, value: Any, filepath: str) -> Tuple[bool, str, List[str]]:
        """
        验证prompt格式
        
        Returns:
            Tuple[是否有效, 错误信息, 模板变量列表]
        """
        if not isinstance(value, dict):
            return False, f"Key '{key}' 的值必须是字典格式", []
        
        if 'template' not in value:
            return False, f"Key '{key}' 缺少 'template' 字段。正确格式: {{key}}: {{template: \"...\"}}", []
        
        template = value['template']
        if not isinstance(template, str) or not template.strip():
            return False, f"Key '{key}' 的 'template' 字段必须是非空字符串", []
        
        # 提取模板变量
        import re
        variables = re.findall(r'\{(\w+)\}', template)
        
        return True, "", variables
    
    def _load_yaml_file(self, filepath: str):
        """加载单个yaml文件"""
        filename = os.path.basename(filepath)
        errors = []
        warnings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                if not data:
                    return [], []
            
            for key, value in data.items():
                # 检查是否是系统提示词配置段
                is_system_section = key.endswith('_prompts') or key == 'prompts'
                
                if is_system_section:
                    # 处理系统提示词
                    if isinstance(value, dict):
                        for sp_key, sp_value in value.items():
                            if sp_key in self.system_prompts:
                                warnings.append(
                                    f"⚠️ System prompt key '{sp_key}' 在 '{filename}' 中被重复定义，"
                                    f"之前的值来自 '{self.system_prompt_sources[sp_key]}'"
                                )
                            else:
                                if not isinstance(sp_value, str) or not sp_value.strip():
                                    errors.append(
                                        f"❌ System prompt key '{sp_key}' 的值必须是字符串格式"
                                    )
                                    continue
                                self.system_prompts[sp_key] = sp_value
                                self.system_prompt_sources[sp_key] = filename
                    elif isinstance(value, str):
                        if key in self.system_prompts:
                            warnings.append(
                                f"⚠️ System prompt key '{key}' 在 '{filename}' 中被重复定义"
                            )
                        else:
                            self.system_prompts[key] = value
                            self.system_prompt_sources[key] = filename
                else:
                    # 处理用户提示词
                    is_valid, error_msg, variables = self._validate_prompt_format(key, value, filepath)
                    
                    if not is_valid:
                        errors.append(f"❌ {error_msg}")
                        continue
                    
                    if key in self.prompts:
                        warnings.append(
                            f"⚠️ Prompt key '{key}' 在 '{filename}' 中被重复定义，"
                            f"之前的值来自 '{self.prompt_sources[key]}'"
                        )
                    else:
                        self.prompts[key] = value
                        self.prompt_sources[key] = filename
                        
        except yaml.YAMLError as e:
            errors.append(f"❌ YAML解析错误 in {filename}: {e}")
        except Exception as e:
            errors.append(f"❌ 加载文件 {filename} 时发生错误: {e}")
        
        return errors, warnings
    
    def _load_all_prompts(self):
        """加载所有yaml文件"""
        prompt_dir = self._get_prompt_dir()
        all_errors = []
        all_warnings = []
        
        if not os.path.exists(prompt_dir):
            all_errors.append(f"❌ Prompt目录不存在: {prompt_dir}")
            return all_errors, all_warnings
        
        for filename in os.listdir(prompt_dir):
            if filename.endswith('.yaml') or filename.endswith('.yml'):
                filepath = os.path.join(prompt_dir, filename)
                errors, warnings = self._load_yaml_file(filepath)
                all_errors.extend(errors)
                all_warnings.extend(warnings)
        
        return all_errors, all_warnings
    
    def get_prompt(self, prompt_type: str, **kwargs) -> str:
        """获取prompt模板并格式化"""
        if prompt_type not in self.prompts:
            # 返回详细的错误信息
            available = list(self.prompts.keys())
            return f"❌ Error: Prompt key '{prompt_type}' not found.\n" \
                   f"Available prompts: {available}\n" \
                   f"Source: {self.prompt_sources.get(prompt_type, 'Unknown')}"
        
        template_data = self.prompts[prompt_type]
        template = template_data.get('template', '')
        
        try:
            return template.format(**kwargs)
        except KeyError as e:
            return f"❌ Error: Missing template variable '{e}' in prompt '{prompt_type}'.\n" \
                   f"Please provide all required variables."
    
    def get_system_prompt(self, prompt_key: str) -> str:
        """获取系统提示词"""
        if prompt_key not in self.system_prompts:
            available = list(self.system_prompts.keys())
            return f"❌ Error: System prompt key '{prompt_key}' not found.\n" \
                   f"Available system prompts: {available}"
        return self.system_prompts[prompt_key]
    
    def list_prompt_types(self) -> List[str]:
        """列出所有可用的prompt类型"""
        return list(self.prompts.keys())
    
    def list_system_prompts(self) -> List[str]:
        """列出所有可用的系统提示词"""
        return list(self.system_prompts.keys())
    
    def get_prompt_info(self, prompt_type: str) -> Optional[PromptInfo]:
        """获取prompt的详细信息"""
        if prompt_type not in self.prompts:
            return None
        
        value = self.prompts[prompt_type]
        import re
        variables = re.findall(r'\{(\w+)\}', value.get('template', ''))
        
        return PromptInfo(
            key=prompt_type,
            source_file=self.prompt_sources.get(prompt_type, 'Unknown'),
            prompt_type=PromptType.USER_PROMPT,
            has_template='template' in value,
            template_variables=variables
        )
    
    def validate_all_prompts(self) -> Tuple[List[str], List[str]]:
        """
        验证所有prompt的有效性
        
        Returns:
            Tuple[错误列表, 警告列表]
        """
        errors = []
        warnings = []
        
        # 检查重复定义
        for key, source in self.prompt_sources.items():
            if key in self.system_prompts:
                warnings.append(
                    f"⚠️ Key '{key}' 同时存在于prompt和system_prompt中"
                )
        
        # 检查每个prompt的有效性
        for key, value in self.prompts.items():
            is_valid, error_msg, _ = self._validate_prompt_format(key, value, self.prompt_sources.get(key, ''))
            if not is_valid:
                errors.append(f"❌ {error_msg}")
        
        return errors, warnings
    
    def get_diagnostics_report(self) -> str:
        """生成诊断报告"""
        errors, warnings = self.validate_all_prompts()
        
        report_lines = [
            "=" * 60,
            "📋 Prompt Management Diagnostics Report",
            "=" * 60,
            "",
            f"📊 Statistics:",
            f"   - User prompts loaded: {len(self.prompts)}",
            f"   - System prompts loaded: {len(self.system_prompts)}",
            f"   - Source files: {len(set(self.prompt_sources.values()) | set(self.system_prompt_sources.values()))}",
            "",
        ]
        
        if errors:
            report_lines.extend([
                "❌ ERRORS:",
                "-" * 40,
            ])
            for error in errors:
                report_lines.append(f"   {error}")
            report_lines.append("")
        
        if warnings:
            report_lines.extend([
                "⚠️ WARNINGS:",
                "-" * 40,
            ])
            for warning in warnings:
                report_lines.append(f"   {warning}")
            report_lines.append("")
        
        report_lines.extend([
            "📝 Loaded Prompts:",
            "-" * 40,
        ])
        
        for key in sorted(self.prompts.keys()):
            source = self.prompt_sources.get(key, 'Unknown')
            report_lines.append(f"   • {key} (from {source})")
        
        report_lines.extend([
            "",
            "🖥️ Loaded System Prompts:",
            "-" * 40,
        ])
        
        for key in sorted(self.system_prompts.keys()):
            source = self.system_prompt_sources.get(key, 'Unknown')
            report_lines.append(f"   • {key} (from {source})")
        
        report_lines.extend([
            "",
            "=" * 60,
        ])
        
        return "\n".join(report_lines)


# 全局prompt管理器实例
_prompt_manager: Optional[PromptManager] = None


def get_prompt_manager() -> PromptManager:
    """获取全局prompt管理器实例"""
    global _prompt_manager
    if _prompt_manager is None:
        _prompt_manager = PromptManager()
    return _prompt_manager


def get_prompt(prompt_type: str, **kwargs) -> str:
    """便捷函数：获取prompt模板并格式化"""
    return get_prompt_manager().get_prompt(prompt_type, **kwargs)


def get_system_prompt(prompt_key: str) -> str:
    """便捷函数：获取系统提示词"""
    return get_prompt_manager().get_system_prompt(prompt_key)


def validate_prompts() -> Tuple[List[str], List[str]]:
    """验证所有prompt的有效性"""
    return get_prompt_manager().validate_all_prompts()


def get_prompts_diagnostics() -> str:
    """获取prompt诊断报告"""
    return get_prompt_manager().get_diagnostics_report()
