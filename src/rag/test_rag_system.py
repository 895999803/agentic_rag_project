"""
RAG系统测试脚本
功能：将PDF文件注入数据库，模拟查询问题，测试RAG系统是否正常工作
"""

import os
import sys

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, project_root)

import PyPDF2
from src.rag.database import Database
from src.rag.embedding import EmbeddingService
from src.rag.query_expansion import QueryExpansion
from src.rag.generator import Generator
from src.rag.evaluator import evaluate_answer_quality


def get_pdf_content(pdf_path: str) -> str:
    """从PDF文件提取文本内容"""
    try:
        pdf_reader = PyPDF2.PdfReader(pdf_path)
        full_text = ""
        for page in pdf_reader.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n\n"
        return full_text.strip()
    except Exception as e:
        print(f"❌ 读取PDF失败: {e}")
        return ""


def inject_pdf_to_database(pdf_path: str, paper_id: str, authors: str = "", 
                          categories: str = "", publish_date: str = "") -> bool:
    """
    将PDF内容注入数据库
    
    Args:
        pdf_path: PDF文件路径
        paper_id: 论文ID
        authors: 作者信息
        categories: 类别
        publish_date: 发布时间
    
    Returns:
        bool: 是否成功
    """
    print("\n" + "="*60)
    print("📄 步骤1: 注入PDF内容到数据库")
    print("="*60)
    
    # 1. 提取PDF内容
    print(f"\n📖 读取PDF文件: {pdf_path}")
    pdf_text = get_pdf_content(pdf_path)
    if not pdf_text:
        print("❌ PDF内容为空")
        return False
    print(f"✅ PDF内容提取成功，共 {len(pdf_text)} 字符")
    
    # 2. 分割PDF内容为chunks
    print("\n✂️  分割PDF内容为chunks...")
    paragraphs = pdf_text.split('\n\n')
    chunks = []
    current_chunk = ""
    chunk_size = 500  # 每个chunk约500字符
    
    for para in paragraphs:
        if len(current_chunk) + len(para) < chunk_size:
            current_chunk += para + "\n\n"
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = para + "\n\n"
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    print(f"✅ 共分割为 {len(chunks)} 个chunks")
    
    # 3. 为每个chunk创建embedding并保存到数据库
    print("\n🔢 为每个chunk创建embedding...")
    embedding_service = EmbeddingService()
    database = Database()
    
    chunks_data = []
    for i, chunk in enumerate(chunks):
        chunk_id = f"{paper_id}_chunk_{i}"
        print(f"  处理 chunk {i+1}/{len(chunks)}: {chunk_id}")
        
        embedding = embedding_service.create_embedding(chunk)
        
        chunk_data = {
            'paper_id': paper_id,
            'chunk_id': chunk_id,
            'content': chunk,
            'embedding': embedding,
            'authors': authors,
            'categories': categories,
            'publish_date': publish_date,
            'page_estimate': i // 3  # 粗略估计页码
        }
        chunks_data.append(chunk_data)
    
    # 4. 批量保存到数据库
    print("\n💾 保存到数据库...")
    saved_count = database.save_chunks_batch(chunks_data)
    print(f"✅ 成功保存 {saved_count} 个chunks到数据库")
    
    return True


def test_rag_query(question: str, paper_id: str) -> dict:
    """
    测试RAG查询功能
    
    Args:
        question: 查询问题
        paper_id: 论文ID
    
    Returns:
        dict: 查询结果
    """
    print("\n" + "="*60)
    print("🔍 步骤2: 测试RAG查询")
    print("="*60)
    
    database = Database()
    embedding_service = EmbeddingService()
    query_expansion = QueryExpansion()
    generator = Generator()
    
    # 1. 查询扩展
    print(f"\n❓ 原始问题: {question}")
    print("\n🔎 进行查询扩展...")
    expansion_result = query_expansion.expand_query(question)
    expanded_queries = expansion_result.get('expanded_queries', [])
    print(f"✅ 生成了 {len(expanded_queries)} 个扩展查询:")
    for i, eq in enumerate(expanded_queries[:5], 1):
        print(f"   {i}. {eq}")
    
    # 2. 从数据库检索相关chunks
    print("\n🔎 从数据库检索相关chunks...")
    query_embedding = embedding_service.create_embedding(question)
    if not query_embedding:
        print("❌ 无法创建查询embedding")
        return {}
    
    similar_chunks = database.search_similar_chunks(
        query_embedding, 
        paper_id=paper_id,
        top_k=10
    )
    print(f"✅ 检索到 {len(similar_chunks)} 个相关chunks")
    
    if not similar_chunks:
        print("❌ 未找到相关chunks")
        return {}
    
    # 3. 显示检索到的chunks及其分数
    print("\n📊 检索结果（按相关性分数排序）:")
    print("-" * 80)
    for i, chunk in enumerate(similar_chunks[:5], 1):
        print(f"\nChunk {i}:")
        print(f"  ID: {chunk.get('chunk_id', 'N/A')}")
        print(f"  相似度分数: {chunk.get('similarity', 0):.4f}")
        print(f"  内容预览: {chunk.get('content', '')[:100]}...")
    print("-" * 80)
    
    # 4. 使用前3个chunks生成答案
    print("\n✍️  使用前3个chunks生成答案...")
    top3_chunks = similar_chunks[:3]
    context_parts = [chunk.get('content', '') for chunk in top3_chunks]
    context = "\n\n".join(context_parts)
    
    answer = generator.answer_question(question, context)
    print(f"✅ 答案生成完成，共 {len(answer)} 字符")
    
    # 5. 使用evaluator评估答案质量
    print("\n📈 评估答案质量...")
    all_chunks = database.get_chunks_by_paper(paper_id)
    context_list = [chunk.get('content', '') for chunk in all_chunks[:5]]
    
    evaluation_result = evaluate_answer_quality(
        question=question,
        context=context_list,
        answer=answer
    )
    
    # 6. 计算答案与chunks的相关性
    print("\n🔗 计算答案与chunks的相关性...")
    answer_embedding = embedding_service.create_embedding(answer)
    chunk_scores = []
    
    for i, chunk in enumerate(all_chunks):
        chunk_embedding = chunk.get('embedding', [])
        if chunk_embedding and answer_embedding:
            similarity = embedding_service.calculate_similarity(answer_embedding, chunk_embedding)
            chunk_scores.append({
                'chunk_id': chunk.get('chunk_id', ''),
                'similarity': similarity,
                'content_preview': chunk.get('content', '')[:100] + '...'
            })
    
    chunk_scores.sort(key=lambda x: x['similarity'], reverse=True)
    
    # 7. 返回完整结果
    return {
        'question': question,
        'expanded_queries': expanded_queries,
        'similar_chunks': similar_chunks,
        'answer': answer,
        'evaluation_result': evaluation_result,
        'chunk_scores': chunk_scores
    }


def print_test_results(results: dict):
    """打印测试结果"""
    print("\n" + "="*60)
    print("📋 测试结果汇总")
    print("="*60)
    
    print(f"\n❓ 查询问题: {results.get('question', 'N/A')}")
    
    # 显示答案
    print("\n💬 生成答案:")
    print("-" * 80)
    print(results.get('answer', 'N/A'))
    print("-" * 80)
    
    # 显示评估结果
    eval_result = results.get('evaluation_result', {})
    if eval_result:
        print("\n📊 答案质量评估:")
        print(f"  总体分数: {eval_result.get('overall_score', 0)}/5.0")
        print(f"  评估通过: {'✅' if eval_result.get('evaluation_passed', False) else '❌'}")
        
        metric_scores = eval_result.get('metric_scores', {})
        if metric_scores:
            print("\n  各维度分数:")
            for metric, score in metric_scores.items():
                print(f"    - {metric}: {score}/5.0")
    
    # 显示答案与chunks的相关性
    print("\n🔗 答案与chunks的相关性（Top 5）:")
    chunk_scores = results.get('chunk_scores', [])
    for i, cs in enumerate(chunk_scores[:5], 1):
        print(f"  {i}. {cs.get('chunk_id', 'N/A')}: {cs.get('similarity', 0):.4f}")
    
    print("\n" + "="*60)
    print("✅ 测试完成！")
    print("="*60)


def main():
    """主函数"""
    print("\n" + "🚀" * 20)
    print("\n🧪 RAG系统测试开始\n")
    print("🚀" * 20)
    
    # 配置测试参数
    pdf_path = os.path.join(project_root, "documents", "2306.04338v1.pdf")
    paper_id = "2306_04338v1"
    authors = "论文作者信息（从PDF提取或手动设置）"
    categories = "cs.CV, cs.LG"
    publish_date = "2023-06-08"
    test_question = "这篇文章的主题是什么？"
    
    # 检查PDF文件是否存在
    if not os.path.exists(pdf_path):
        print(f"❌ PDF文件不存在: {pdf_path}")
        print("\n请确保 documents 文件夹下有PDF文件")
        return
    
    print(f"\n📁 PDF文件路径: {pdf_path}")
    print(f"📝 论文ID: {paper_id}")
    
    # 步骤1: 注入PDF到数据库
    success = inject_pdf_to_database(pdf_path, paper_id, authors, categories, publish_date)
    if not success:
        print("\n❌ PDF注入失败")
        return
    
    # 步骤2: 测试RAG查询
    results = test_rag_query(test_question, paper_id)
    if not results:
        print("\n❌ RAG查询失败")
        return
    
    # 打印测试结果
    print_test_results(results)


if __name__ == "__main__":
    main()
