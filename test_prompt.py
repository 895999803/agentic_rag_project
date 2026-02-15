#!/usr/bin/env python3
"""
测试prompt调用是否正常工作的脚本
"""
import sys
import os

# 确保项目根目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.model.model import LLMModel
from src.model.prompt import get_prompt, get_system_prompt
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_query_expansion_prompt():
    """测试查询扩展prompt"""
    print("\n" + "="*60)
    print("测试1: query_expansion prompt")
    print("="*60)
    
    try:
        prompt = get_prompt('query_expansion', original_query="机器学习")
        print(f"Prompt内容:\n{prompt}")
        print("\n✅ prompt获取成功")
        return True
    except Exception as e:
        print(f"❌ prompt获取失败: {e}")
        return False

def test_answer_evaluation_prompt():
    """测试答案评估prompt"""
    print("\n" + "="*60)
    print("测试2: answer_evaluation prompt")
    print("="*60)
    
    try:
        prompt = get_prompt(
            'answer_evaluation',
            question="什么是机器学习？",
            context="机器学习是人工智能的一个分支...",
            answer="机器学习是一门研究如何让计算机通过数据学习的学科。"
        )
        print(f"Prompt内容:\n{prompt}")
        print("\n✅ prompt获取成功")
        return True
    except Exception as e:
        print(f"❌ prompt获取失败: {e}")
        return False

def test_chunk_relevance_prompt():
    """测试chunk相关性评估prompt"""
    print("\n" + "="*60)
    print("测试3: chunk_relevance prompt")
    print("="*60)
    
    try:
        prompt = get_prompt(
            'chunk_relevance',
            query="什么是深度学习？",
            chunk="深度学习是机器学习的一种方法，使用多层神经网络。"
        )
        print(f"Prompt内容:\n{prompt}")
        print("\n✅ prompt获取成功")
        return True
    except Exception as e:
        print(f"❌ prompt获取失败: {e}")
        return False

def test_system_prompt():
    """测试系统提示词"""
    print("\n" + "="*60)
    print("测试4: system_prompt")
    print("="*60)
    
    try:
        system_prompt = get_system_prompt('search_expert')
        print(f"System Prompt内容:\n{system_prompt}")
        print("\n✅ system_prompt获取成功")
        return True
    except Exception as e:
        print(f"❌ system_prompt获取失败: {e}")
        return False

def test_model_call():
    """测试实际的model调用"""
    print("\n" + "="*60)
    print("测试5: 实际model调用")
    print("="*60)
    
    try:
        model = LLMModel()
        
        # 测试简单的调用
        print("进行简单的model调用测试...")
        response = model.call_with_system_prompt(
            system_prompt="You are a helpful assistant. Reply with exactly 'OK'.",
            user_message="Test"
        )
        
        if response and "OK" in response.strip():
            print(f"Model调用成功，响应: {response.strip()}")
            print("\n✅ model调用成功")
            return True
        else:
            print(f"Model调用成功但响应不符合预期: {response}")
            print("\n⚠️ model调用有警告")
            return True
    except Exception as e:
        print(f"❌ model调用失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_query_expansion_with_model():
    """测试完整的查询扩展流程"""
    print("\n" + "="*60)
    print("测试6: 完整的查询扩展流程")
    print("="*60)
    
    try:
        from src.rag.query_expansion import QueryExpansion
        
        qe = QueryExpansion()
        result = qe.expand_query("机器学习")
        
        print(f"原始查询: 机器学习")
        print(f"扩展查询: {result.get('expanded_queries', [])}")
        print(f"建议关键词: {result.get('suggested_keywords', [])}")
        print(f"搜索类别: {result.get('search_categories', [])}")
        
        if result.get('expanded_queries'):
            print("\n✅ 查询扩展成功")
            return True
        else:
            print("\n⚠️ 查询扩展返回空结果（可能是LLM返回格式问题）")
            return False
    except Exception as e:
        print(f"❌ 查询扩展失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_answer_evaluation_with_model():
    """测试完整的答案评估流程"""
    print("\n" + "="*60)
    print("测试7: 完整的答案评估流程")
    print("="*60)
    
    try:
        from src.rag.evaluator import evaluate_answer_quality
        
        question = "什么是机器学习？"
        context = ["机器学习是人工智能的一个重要分支，它使计算机能够从数据中学习而无需明确编程。"]
        answer = "机器学习是一门研究如何让计算机通过数据自动学习和改进的学科。"
        
        result = evaluate_answer_quality(
            question=question,
            context=context,
            answer=answer,
            prompt_type='answer_evaluation'
        )
        
        print(f"问题: {question}")
        print(f"评估结果: {result}")
        
        if result.get('evaluation_passed'):
            print("\n✅ 答案评估成功")
            return True
        else:
            print(f"\n⚠️ 答案评估返回: {result.get('details', 'Unknown error')}")
            return False
    except Exception as e:
        print(f"❌ 答案评估失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("="*60)
    print("Prompt测试套件")
    print("="*60)
    
    results = []
    
    # 测试prompt获取
    results.append(("query_expansion prompt", test_query_expansion_prompt()))
    results.append(("answer_evaluation prompt", test_answer_evaluation_prompt()))
    results.append(("chunk_relevance prompt", test_chunk_relevance_prompt()))
    results.append(("system_prompt", test_system_prompt()))
    
    # 测试model调用
    results.append(("model call", test_model_call()))
    
    # 测试完整流程
    results.append(("query_expansion with model", test_query_expansion_with_model()))
    results.append(("answer_evaluation with model", test_answer_evaluation_with_model()))
    
    # 汇总结果
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n总计: {passed} 通过, {failed} 失败")
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
