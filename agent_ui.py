#!/usr/bin/env python3
"""
学术论文推荐Agent UI
"""

import streamlit as st
import json
import pandas as pd
from datetime import datetime
from src.agent.agent import Agent

import logging
import os
# 使用项目根目录的logs文件夹
PROJECT_ROOT = os.path.dirname(__file__)
LOG_DIR = os.path.join(PROJECT_ROOT, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'agent_ui.log')

# 清除现有处理器
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# 创建专用的logger
logger = logging.getLogger('agent_ui')
logger.setLevel(logging.INFO)

# 添加文件处理器
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

def get_paper_content(url):
    """获取论文内容"""
    try:
        from src.external_tools.external_tools import ExternalTools
        external_tools = ExternalTools()
        content = external_tools.get_arxiv_paper_content(url)
        return content
    except Exception as e:
        logger.error(f"获取论文内容失败: {e}")
        return f"获取论文内容失败: {str(e)}"

def summarize_paper(paper_content):
    """使用LLM总结论文"""
    try:
        from src.external_tools.external_tools import ExternalTools
        external_tools = ExternalTools()
        summary = external_tools.summarize_paper(paper_content)
        return summary
    except Exception as e:
        logger.error(f"论文总结失败: {e}")
        return f"论文总结失败: {str(e)}"

# 初始化session state
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'main'
if 'selected_paper_index' not in st.session_state:
    st.session_state.selected_paper_index = None
if "agent_context" not in st.session_state:
    st.session_state.agent_context = None
if 'rag_page' not in st.session_state:
    st.session_state.rag_page = False

# 页面配置
st.set_page_config(
    page_title="学术论文推荐Agent",
    page_icon="📚",
    layout="wide"
)

# 初始化RAG系统
if 'rag_system' not in st.session_state:
    st.session_state.rag_system = None
if 'pdf_chunks_injected' not in st.session_state:
    st.session_state.pdf_chunks_injected = False

# 样式定制
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: 600;
        color: #2c3e50;
        margin-bottom: 1rem;
    }
    .search-container {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 8px;
        margin-bottom: 2rem;
    }
    .paper-table {
        background: white;
        border-radius: 8px;
        padding: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .footer-note {
        text-align: center;
        color: #6c757d;
        font-size: 0.9rem;
        margin-top: 2rem;
        padding: 1rem;
        border-top: 1px solid #dee2e6;
    }
    .pdf-scroll-box {
        height: 600px;
        overflow-y: auto;
        padding: 1rem;
        border: 1px solid #ddd;
        border-radius: 8px;
        background-color: #ffffff;
    }
    .scroll-box {
        max-height: 400px;
        overflow-y: auto;
        padding: 1rem;
        border: 1px solid #ddd;
        border-radius: 8px;
        background-color: #ffffff;
    }
    .tab-scroll-box {
        max-height: 500px;
        overflow-y: auto;
        padding: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


def check_prompts_and_block_if_needed():
    """自动检查Prompt配置，如果有错误则阻止继续使用并显示错误"""
    try:
        from src.model.prompt import get_prompts_diagnostics, validate_prompts
        
        errors, warnings = validate_prompts()
        
        if errors or warnings:
            # 显示错误/警告
            st.error("❌ Prompt 配置存在严重问题，系统无法正常运行！")
            
            if errors:
                st.markdown("### 🔴 错误 (必须修复才能继续)")
                for error in errors:
                    st.error(f"  • {error}")
            
            if warnings:
                st.markdown("### 🟡 警告 (建议修复)")
                for warning in warnings:
                    st.warning(f"  • {warning}")
            
            st.markdown("""
            ### 📋 修复步骤：
            
            1. **修改 Prompt 文件**: 检查 `src/model/prompt/` 目录下的 yaml 文件
            2. **确保格式正确**: 每个 prompt 必须包含 `template` 字段
            3. **避免重复 Key**: 确保没有在多个文件中定义相同的 prompt key
            4. **修改后重启**: 修改后需要重启应用才能生效
            
            """)
            
            st.stop()
        
        # 无错误时静默通过，不显示任何提示
        
    except Exception as e:
        st.error(f"❌ Prompt 诊断检查失败: {e}")
        st.stop()


def show_main_page():
    """显示主搜索页面"""
    col1, col2 = st.columns([10, 1])

    with col1:
        st.markdown('<div class="main-header">🤖 论文推荐系统</div>', unsafe_allow_html=True)
        # st.markdown("### 使用智能Agent进行论文搜索和精读")

    with col2:
        if st.session_state.get('current_page') != 'main':
            if st.button("← 返回", type="secondary"):
                st.session_state.current_page = 'main'
                st.rerun()

    # 自动检查Prompt配置
    check_prompts_and_block_if_needed()

    query = st.text_input("请输入搜索查询:", placeholder="例如：机器学习、深度学习，自然语言处理...")

    if st.button("开始搜索"):
        if query.strip():
            with st.spinner("正在处理最终结果..."):
                try:
                    agent = Agent()
                    result = agent.run(query)

                    if result.get('state') == 'DONE':
                        st.success("搜索完成！")
                        st.session_state.agent_context = agent.context
                        st.session_state.current_page = 'result_page'
                        st.rerun()
                    else:
                        st.error(f"搜索失败: {result.get('response', '未知错误')}")
                except Exception as e:
                    st.error(f"搜索过程中发生错误: {str(e)}")
        else:
            st.warning("请输入搜索查询")


def show_result_page():
    """显示搜索结果页面"""
    col1, col2 = st.columns([10, 1])

    with col1:
        st.markdown('<div class="main-header">📋 论文推荐列表</div>', unsafe_allow_html=True)

    with col2:
        if st.button("← 返回", type="secondary"):
            st.session_state.current_page = 'main'
            st.rerun()

    st.markdown('<div class="paper-table">', unsafe_allow_html=True)

    agent_context = st.session_state.agent_context

    if agent_context.get('used_tool', False) and 'arxiv' in agent_context.get('tool_name', '').lower():

        search_results = agent_context.get('search_results', {})
        if search_results.get('success', False):
            papers = search_results.get('papers', [])
            df_data = []

            if papers:
                for i, paper in enumerate(papers, 1):
                    df_data.append({
                        '标题': paper.get('title', ''), 
                        '作者': ', '.join(paper.get('authors', [])),
                        '发表时间': paper.get('published', ''), 
                        '链接': paper.get('link', ''), 
                        '类别': paper.get('category', '')
                    })

            if df_data:
                df = pd.DataFrame(df_data)
            else:
                df = pd.DataFrame()

            if df_data:
                header_cols = st.columns([3, 2, 2, 2, 2, 1])
                with header_cols[0]:
                    st.write("**标题**")
                with header_cols[1]:
                    st.write("**作者**")
                with header_cols[2]:
                    st.write("**发表时间**")
                with header_cols[3]:
                    st.write("**链接**")
                with header_cols[4]:
                    st.write("**类别**")
                with header_cols[5]:
                    st.write("**操作**")

                for i in range(len(df_data)):
                    paper_info = df.iloc[i]
                    cols = st.columns([3, 2, 2, 2, 2, 1])

                    with cols[0]:
                        st.write(f"**{paper_info['标题']}**")
                    with cols[1]:
                        st.write(paper_info['作者'])
                    with cols[2]:
                        st.write(paper_info['发表时间'])
                    with cols[3]:
                        st.write(paper_info['链接'])
                    with cols[4]:
                        st.write(paper_info['类别'])
                    with cols[5]:
                        if st.button(f"论文精读", key=f"detail_btn_{i}"):
                            st.session_state.selected_paper_index = i
                            st.session_state.current_page = 'rag_page'
                            st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)
        elif search_results.get('success', False) == False:
            st.markdown('<div class="paper-table">', unsafe_allow_html=True)
            st.error("❌ arXiv搜索失败")
            st.write(f"原始关键词：{search_results.get('query', '未知')}")
            st.warning("提示：请检查关键词或尝试使用更准确的学术术语。")
            st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("未找到相关论文")


def show_rag_page():
    """显示RAG系统页面"""
    current_paper_index = st.session_state.selected_paper_index
    cached_paper_index = st.session_state.get("cached_paper_index")
    
    if current_paper_index != cached_paper_index or "pdf_text" not in st.session_state:
        paper = st.session_state.agent_context.get('search_results', {}).get('papers', [])[current_paper_index]
        
        if not paper.get('link'):
            st.warning("无法获取论文链接")
            return

        from pathlib import Path
        
        if not paper.get('link').endswith('.pdf'):
            if paper.get('link').endswith('/'):
                pdf_url = paper.get('link')[:-1] + '.pdf'
            else:
                pdf_url = paper.get('link') + '.pdf'
        else:
            pdf_url = paper.get('link')

        arxiv_id = pdf_url.split('/')[-1].replace('.pdf', '')
        filename = f"{arxiv_id}.pdf"

        current_dir = Path(__file__).parent.parent.parent
        documents_dir = current_dir / "documents"
        file_path = documents_dir / filename

        if not file_path.exists():
            with st.spinner('正在下载PDF文件...'):
                from src.external_tools.external_tools import ExternalTools
                external_tools = ExternalTools()
                pdf_path = external_tools.download_arxiv_pdf(paper.get('link', ''))
                if pdf_path and not pdf_path.startswith('下载PDF失败'):
                    st.success(f"PDF文件已下载: {filename}")
                    file_path = Path(pdf_path)
                else:
                    st.error(f"PDF下载失败: {pdf_path}")
                    return

        try:
            import PyPDF2
            
            pdf_reader = PyPDF2.PdfReader(str(file_path))
            num_pages = len(pdf_reader.pages)
            
            st.session_state["pdf_num_pages"] = num_pages
            
            if "pdf_pages" not in st.session_state or cached_paper_index != current_paper_index:
                st.session_state["pdf_pages"] = []
                for page in pdf_reader.pages:
                    st.session_state["pdf_pages"].append(page.extract_text())
            
            full_text = ""
            for page in st.session_state["pdf_pages"]:
                full_text += page + "\n\n"
            st.session_state["pdf_text"] = full_text.strip()
            
            st.session_state["cached_paper_index"] = current_paper_index
            st.session_state["pdf_file_path"] = str(file_path)
            
        except Exception as e:
            st.error(f"无法读取PDF内容: {e}")

    col_title, col_back = st.columns([10, 1])

    with col_title:
        st.title("🤖 RAG 系统")

    with col_back:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("← 返回", type="secondary"):
            st.session_state.current_page = 'result_page'
            st.session_state.rag_page = False
            st.rerun()

    col_left, col_right = st.columns(2)

    with col_left:
        try:
            import base64
            from pathlib import Path
            
            file_path = st.session_state.get("pdf_file_path", "")
            
            if file_path and Path(file_path).exists():
                with open(file_path, "rb") as f:
                    base64_pdf = base64.b64encode(f.read()).decode("utf-8")

                pdf_display = f"""
                    <iframe
                        src="data:application/pdf;base64,{base64_pdf}"
                        width="100%"
                        height="800"
                        type="application/pdf">
                    </iframe>
                    """
                st.markdown(pdf_display, unsafe_allow_html=True)
            else:
                st.warning("PDF文件不存在")
                
        except Exception as e:
            st.error(f"无法显示PDF: {e}")

    with col_right:
        tab1, tab2, tab3 = st.tabs(["🌐 论文翻译", "📝 论文总结", "🔍 论文检索"])

        with tab1:
            num_pages = st.session_state.get("pdf_num_pages", 0)
            
            if num_pages > 0:
                col_select, col_btn = st.columns([3, 1])
                with col_select:
                    page_options = [f"第 {i+1} 页" for i in range(num_pages)]
                    selected_page = st.selectbox("选择要翻译的页面:", page_options, key="page_select")
                
                with col_btn:
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("翻译", key="btn_translate_page"):
                        page_index = int(selected_page.split(" ")[1]) - 1
                        
                        pdf_pages = st.session_state.get("pdf_pages", [])
                        if pdf_pages and page_index < len(pdf_pages):
                            page_text = pdf_pages[page_index]
                            if page_text:
                                with st.spinner(f"正在翻译第 {page_index + 1} 页，请稍候..."):
                                    try:
                                        from src.external_tools.external_tools import ExternalTools
                                        external_tools = ExternalTools()
                                        
                                        translated_text = external_tools.translate_text_with_marianmt(page_text)
                                        
                                        if "page_translations" not in st.session_state:
                                            st.session_state["page_translations"] = {}
                                        st.session_state["page_translations"][page_index] = translated_text
                                        st.session_state["translate_page_index"] = page_index
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"翻译失败: {str(e)}")
                            else:
                                st.warning(f"第 {page_index + 1} 页没有可翻译的内容")

            page_translations = st.session_state.get("page_translations", {})
            current_page = st.session_state.get("translate_page_index", None)
            
            if current_page is not None and current_page in page_translations:
                st.markdown(f"**第 {current_page + 1} 页翻译结果:**")
                st.markdown(page_translations[current_page])
            else:
                st.info("选择页面后点击「翻译」按钮开始翻译")

        with tab2:
            if st.button("生成论文总结", key="btn_summary"):
                with st.spinner("正在总结论文，请稍候..."):
                    try:
                        from src.external_tools.external_tools import ExternalTools
                        external_tools = ExternalTools()

                        pdf_text = st.session_state.get("pdf_text", "")
                        if pdf_text:
                            summary = external_tools.summarize_paper(pdf_text)
                            st.session_state["summary"] = summary
                        else:
                            st.warning("没有可总结的内容")
                    except Exception as e:
                        st.error(f"总结失败: {str(e)}")

            summary_content = st.session_state.get("summary", "点击「生成论文总结」按钮开始总结")
            st.markdown(summary_content)

        with tab3:
            paper = st.session_state.agent_context.get('search_results', {}).get('papers', [])[current_paper_index]
            arxiv_id = paper.get('link', '').split('/')[-1].replace('.pdf', '').replace('.', '_')
            
            authors = ', '.join(paper.get('authors', []))
            categories = paper.get('category', '')
            publish_date = paper.get('published', '')
            
            pdf_text = st.session_state.get("pdf_text", "")
            
            try:
                from src.rag.database import Database
                database = Database()
                chunks_exist = database.check_chunks_exists(arxiv_id)
                chunks_count = database.get_chunks_count(arxiv_id) if chunks_exist else 0
            except Exception as e:
                chunks_exist = False
                chunks_count = 0
            
            if pdf_text:
                if chunks_exist and chunks_count > 0:
                    st.success(f"✅ PDF内容已注入数据库 (共 {chunks_count} 个chunks--{arxiv_id})")
                else:
                    st.warning("⚠️ PDF内容尚未注入数据库")
            
            col_inject, col_reinject = st.columns([2, 2])
            with col_inject:
                if st.button("📥 注入数据到数据库", key="btn_inject_data"):
                    if pdf_text:
                        with st.spinner("正在将PDF内容注入数据库..."):
                            try:
                                from src.rag.embedding import EmbeddingService
                                from src.rag.database import Database
                                
                                paragraphs = pdf_text.split('\n\n')
                                chunks = []
                                current_chunk = ""
                                chunk_size = 500
                                
                                for para in paragraphs:
                                    if len(current_chunk) + len(para) < chunk_size:
                                        current_chunk += para + "\n\n"
                                    else:
                                        if current_chunk:
                                            chunks.append(current_chunk.strip())
                                        current_chunk = para + "\n\n"
                                if current_chunk:
                                    chunks.append(current_chunk.strip())
                                st.write(f"chunks size = {len(chunks)}")
                                
                                embedding_service = EmbeddingService()
                                database = Database()
                                
                                chunks_data = []
                                for i, chunk in enumerate(chunks):
                                    chunk_id = f"{arxiv_id}_chunk_{i}"
                                    embedding = embedding_service.create_embedding(chunk)
                                    
                                    chunk_data = {
                                        'paper_id': arxiv_id,
                                        'chunk_id': chunk_id,
                                        'content': chunk,
                                        'embedding': embedding,
                                        'authors': authors,
                                        'categories': categories,
                                        'publish_date': publish_date,
                                        'page_estimate': i // 3
                                    }
                                    chunks_data.append(chunk_data)
                                
                                saved_count = database.save_chunks_batch(chunks_data)
                                st.success(f"成功注入 {saved_count} 个chunks到数据库！")
                                st.rerun()
                            except Exception as e:
                                st.error(f"数据注入失败: {str(e)}")
            
            with col_reinject:
                if chunks_exist:
                    if st.button("🔄 重新注入数据", key="btn_reinject_data"):
                        with st.spinner("正在重新注入数据..."):
                            try:
                                from src.rag.database import Database
                                database = Database()
                                database.delete_chunks_by_paper(arxiv_id)
                                
                                if pdf_text:
                                    from src.rag.embedding import EmbeddingService
                                    
                                    paragraphs = pdf_text.split('\n\n')
                                    chunks = []
                                    current_chunk = ""
                                    chunk_size = 500
                                    
                                    for para in paragraphs:
                                        if len(current_chunk) + len(para) < chunk_size:
                                            current_chunk += para + "\n\n"
                                        else:
                                            if current_chunk:
                                                chunks.append(current_chunk.strip())
                                            current_chunk = para + "\n\n"
                                    if current_chunk:
                                        chunks.append(current_chunk.strip())
                                    
                                    st.write(f"chunks size = {len(chunks)}")
                                    
                                    embedding_service = EmbeddingService()
                                    chunks_data = []
                                    for i, chunk in enumerate(chunks):
                                        chunk_id = f"{arxiv_id}_chunk_{i}"
                                        embedding = embedding_service.create_embedding(chunk)
                                        
                                        chunk_data = {
                                            'paper_id': arxiv_id,
                                            'chunk_id': chunk_id,
                                            'content': chunk,
                                            'embedding': embedding,
                                            'authors': authors,
                                            'categories': categories,
                                            'publish_date': publish_date,
                                            'page_estimate': i // 3
                                        }
                                        chunks_data.append(chunk_data)
                                    
                                    saved_count = database.save_chunks_batch(chunks_data)
                                    st.success(f"重新注入完成，共 {saved_count} 个chunks！")
                                    st.rerun()
                            except Exception as e:
                                st.error(f"重新注入失败: {str(e)}")
            
            st.markdown("---")
            
            # ========== 显示论文元数据 ==========
            with st.expander("📋 论文信息", expanded=False):
                st.write(f"**论文ID:** {arxiv_id}")
                st.write(f"**作者:** {authors}")
                st.write(f"**类别:** {categories}")
                st.write(f"**发布时间:** {publish_date}")
            
            # ========== 检索区域 - 7步流程 ==========
            search_query = st.text_input(
                "输入检索问题:",
                placeholder="例如：这篇论文的主要贡献是什么？",
                key="rag_search_query"
            )
            
            if st.button("🔍 开始检索", key="btn_search"):
                if search_query.strip():
                    if not chunks_exist:
                        st.warning("请先点击「注入数据到数据库」按钮")
                        st.session_state["search_result"] = None
                    else:
                        with st.spinner("正在检索相关内容..."):
                            try:
                                # ========== 步骤1: 查询扩展 ==========
                                logger.info("步骤1: 开始查询扩展")
                                st.write("📝 步骤1: 查询扩展中...")
                                
                                from src.rag.query_expansion import QueryExpansion
                                query_expansion = QueryExpansion()
                                expansion_result = query_expansion.expand_query(search_query)
                                expanded_queries = expansion_result.get('expanded_queries', [])
                                
                                if expanded_queries:
                                    logger.info(f"查询扩展成功，生成了 {len(expanded_queries)} 个扩展查询")
                                    st.success(f"✅ 查询扩展成功 (共 {len(expanded_queries)} 个)")
                                else:
                                    logger.warning("查询扩展返回空结果，将使用原问题进行查询")
                                    st.warning("⚠️ 没有合适的扩展可用，使用原问题进行查询")
                                    expanded_queries = [search_query]
                                
                                # ========== 步骤2: 检索数据库找到相关的chunks ==========
                                logger.info("步骤2: 从数据库检索相关chunks")
                                st.write("🔍 步骤2: 检索相关chunks...")
                                
                                from src.rag.embedding import EmbeddingService
                                from src.rag.database import Database
                                from src.rag.generator import Generator
                                from src.rag.evaluator import evaluate_answer_quality
                                
                                embedding_service = EmbeddingService()
                                query_embedding = embedding_service.create_embedding(search_query)
                                
                                if not query_embedding:
                                    logger.error("创建查询embedding失败")
                                    st.error("❌ 无法创建查询embedding")
                                    raise Exception("Query embedding creation failed")
                                
                                database = Database()
                                retrieved_chunks = database.search_similar_chunks(
                                    query_embedding, 
                                    paper_id=arxiv_id,
                                    top_k=10
                                )
                                
                                if not retrieved_chunks:
                                    logger.warning("未找到相关chunks")
                                    st.warning("未找到相关chunks")
                                    st.session_state["search_result"] = None
                                    st.stop()
                                
                                logger.info(f"检索成功，找到 {len(retrieved_chunks)} 个相关chunks")
                                st.success(f"✅ 检索成功 (共 {len(retrieved_chunks)} 个chunks)")
                                
                                # ========== 步骤3: 利用LLM对找到的相关chunks进行打分 ==========
                                logger.info("步骤3: 对检索到的chunks进行打分")
                                st.write("📊 步骤3: 对chunks进行打分...")
                                
                                chunk_scores_with_ranking = []
                                for i, chunk in enumerate(retrieved_chunks):
                                    chunk_content = chunk.get('content', '')
                                    if chunk_content:
                                        evaluation = evaluate_answer_quality(
                                            question=search_query,
                                            context=[chunk_content],
                                            answer=chunk_content,
                                            prompt_type='chunk_relevance'
                                        )
                                        
                                        chunk_scores_with_ranking.append({
                                            'chunk_index': i,
                                            'chunk_id': chunk.get('chunk_id', ''),
                                            'content': chunk_content,
                                            'authors': chunk.get('authors', ''),
                                            'categories': chunk.get('categories', ''),
                                            'publish_date': chunk.get('publish_date', ''),
                                            'page_estimate': chunk.get('page_estimate', 0),
                                            'retrieval_similarity': chunk.get('similarity', 0),
                                            'evaluation_score': evaluation.get('overall_score', 0),
                                            'evaluation_details': evaluation
                                        })
                                
                                chunk_scores_with_ranking.sort(
                                    key=lambda x: x['evaluation_score'], 
                                    reverse=True
                                )
                                
                                logger.info(f"Chunk打分完成，Top分数: {chunk_scores_with_ranking[0]['evaluation_score'] if chunk_scores_with_ranking else 0}")
                                st.success(f"✅ Chunk打分完成")
                                
                                # ========== 步骤4: 根据打分结果选择分数最高的3-5个chunks ==========
                                logger.info("步骤4: 选择Top chunks作为参考文本")
                                st.write("🏆 步骤4: 选择Top chunks...")
                                
                                top_chunks_for_reference = chunk_scores_with_ranking[:5]
                                logger.info(f"选择前 {len(top_chunks_for_reference)} 个chunks作为参考文本")
                                
                                reference_context_parts = []
                                for chunk in top_chunks_for_reference:
                                    reference_context_parts.append(chunk['content'])
                                reference_context = "\n\n".join(reference_context_parts)
                                
                                st.success(f"✅ 选择 {len(top_chunks_for_reference)} 个chunks作为参考文本")
                                
                                # ========== 步骤5: 利用参考文本和LLM回答原始问题 ==========
                                logger.info("步骤5: 生成答案")
                                st.write("✍️ 步骤5: 生成答案...")
                                
                                generator = Generator()
                                answer = generator.answer_question(search_query, reference_context)
                                
                                logger.info(f"答案生成完成，长度: {len(answer)} 字符")
                                st.success("✅ 答案生成完成")
                                
                                # ========== 步骤6: 对答案进行打分 ==========
                                logger.info("步骤6: 对答案进行打分")
                                st.write("⭐ 步骤6: 对答案打分...")
                                
                                reference_contents = [chunk['content'] for chunk in top_chunks_for_reference]
                                answer_evaluation = evaluate_answer_quality(
                                    question=search_query,
                                    context=reference_contents,
                                    answer=answer
                                )
                                
                                answer_quality_score = answer_evaluation.get('overall_score', 0)
                                answer_quality_normalized = answer_quality_score / 5.0 if answer_evaluation.get('max_score', 5.0) > 0 else 0
                                
                                logger.info(f"答案评分: {answer_quality_score}/5.0")
                                st.success(f"✅ 答案评分: {answer_quality_score}/5.0")
                                
                                # ========== 步骤7: 保存结果并显示 ==========
                                logger.info("步骤7: 保存并显示结果")
                                
                                st.session_state["search_result"] = {
                                    'original_query': search_query,
                                    'expanded_queries': expanded_queries,
                                    'retrieved_chunks': retrieved_chunks,
                                    'top_reference_chunks': top_chunks_for_reference,
                                    'chunk_rankings': chunk_scores_with_ranking,
                                    'answer': answer,
                                    'answer_evaluation': answer_evaluation,
                                    'answer_quality_score': round(answer_quality_normalized, 4)
                                }
                                
                                logger.info("检索流程完成")
                                st.rerun()
                                
                            except Exception as e:
                                logger.error(f"检索过程出错: {str(e)}")
                                import traceback
                                traceback.print_exc()
                                st.error(f"检索失败: {str(e)}")
                                st.session_state["search_result"] = None
                else:
                    st.warning("请输入检索问题")
                    st.session_state["search_result"] = None
            
            # ========== 显示检索结果 ==========
            search_result = st.session_state.get("search_result")
            
            if search_result:
                st.markdown("### 📊 检索结果")
                
                # 显示原始查询
                st.write(f"**原始查询:** {search_result.get('original_query', '')}")
                
                # 显示查询扩展结果
                expanded_queries = search_result.get('expanded_queries', [])
                if expanded_queries:
                    with st.expander("🔍 查询扩展结果", expanded=False):
                        st.write("**扩展查询:**")
                        for i, eq in enumerate(expanded_queries[:5], 1):
                            st.write(f"  {i}. {eq}")
                
                # 显示答案
                st.markdown("#### 💬 答案")
                answer = search_result.get('answer', '')
                st.write(answer)
                
                # 显示答案评分
                st.markdown("#### 🎯 答案评分")
                answer_eval = search_result.get('answer_evaluation', {})
                answer_score = search_result.get('answer_quality_score', 0)
                
                col1, col2 = st.columns([1, 3])
                with col1:
                    st.metric("答案质量评分", f"{answer_score:.2%}")
                with col2:
                    if answer_eval:
                        metric_scores = answer_eval.get('metric_scores', {})
                        if metric_scores:
                            st.write("各维度分数:")
                            for metric, score in metric_scores.items():
                                st.write(f"  - {metric}: {score}/5.0")
                
                # 显示作为参考文本的chunks
                st.markdown("#### 📄 参考文本 (Top Chunks)")
                top_chunks = search_result.get('top_reference_chunks', [])
                if top_chunks:
                    for i, chunk in enumerate(top_chunks, 1):
                        score = chunk.get('evaluation_score', 0)
                        with st.expander(f"Chunk {i} (评分: {score}/5.0)", expanded=(i==1)):
                            st.write(f"**Chunk ID:** {chunk.get('chunk_id', 'N/A')}")
                            st.write(f"**检索相似度:** {chunk.get('retrieval_similarity', 0):.4f}")
                            st.write(f"**LLM评估分数:** {score}/5.0")
                            st.markdown("---")
                            st.write(chunk.get('content', ''))
                
                # 显示所有chunks的排名
                st.markdown("#### 📈 所有Chunks排名")
                chunk_rankings = search_result.get('chunk_rankings', [])
                if chunk_rankings:
                    ranking_data = []
                    for i, chunk in enumerate(chunk_rankings, 1):
                        ranking_data.append({
                            '排名': i,
                            'Chunk ID': chunk.get('chunk_id', ''),
                            '检索相似度': f"{chunk.get('retrieval_similarity', 0):.4f}",
                            'LLM评分': f"{chunk.get('evaluation_score', 0)}/5.0"
                        })
                    ranking_df = pd.DataFrame(ranking_data)
                    st.dataframe(ranking_df, width=600)
            
            else:
                st.info("输入问题并点击「开始检索」进行搜索")


# 页面路由
if st.session_state.current_page == 'rag_page':
    show_rag_page()
elif st.session_state.current_page == 'result_page':
    show_result_page()
else:
    show_main_page()
