from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os
import logging
from src.agent.agent import Agent
from src.rag.rag_system import RAGSystem

# 配置日志 - 使用项目logs文件夹
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(PROJECT_ROOT, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'app.log')

# 清除现有处理器
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# 创建专用的logger
logger = logging.getLogger('app')
logger.setLevel(logging.INFO)

# 添加文件处理器
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

app = Flask(__name__)
CORS(app)

# 初始化组件
agent = Agent()
rag_system = RAGSystem()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/search')
def search():
    """搜索页面"""
    return render_template('search.html')

@app.route('/paper/<paper_id>')
def paper_detail(paper_id):
    """论文详情页面"""
    return render_template('paper_detail.html', paper_id=paper_id)

@app.route('/api/agent/search', methods=['POST'])
def api_agent_search():
    """Agent搜索API - 使用新的Agent框架"""
    try:
        data = request.json
        query = data.get('query', '')
        
        if not query:
            return jsonify({'error': '查询不能为空'}), 400
        
        # 使用Agent处理查询
        agent_result = agent.run(query)
        
        return jsonify(agent_result)
        
    except Exception as e:
        logger.error(f"Agent搜索失败: {e}")
        return jsonify({'error': 'Agent搜索失败，请稍后重试'}), 500

@app.route('/api/search', methods=['POST'])
def api_search():
    """传统搜索API - 保持向后兼容"""
    try:
        data = request.json
        query = data.get('query', '')
        user_selections = data.get('user_selections', None)
        
        if not query:
            return jsonify({'error': '查询不能为空'}), 400
        
        # 使用RAG系统检索论文
        result = rag_system.search_and_retrieve(query, top_k=10)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"搜索失败: {e}")
        return jsonify({'error': '搜索失败，请稍后重试'}), 500

@app.route('/api/query_expansion', methods=['POST'])
def api_query_expansion():
    """查询扩展API"""
    try:
        data = request.json
        query = data.get('query', '')
        
        if not query:
            return jsonify({'error': '查询不能为空'}), 400
        
        # 使用RAG系统获取查询扩展选项
        expansion_result = rag_system.get_query_expansion_options(query)
        
        return jsonify(expansion_result)
        
    except Exception as e:
        logger.error(f"查询扩展失败: {e}")
        return jsonify({'error': '查询扩展失败，请稍后重试'}), 500

@app.route('/api/paper/<paper_id>')
def api_get_paper(paper_id):
    """获取论文详情API"""
    try:
        # 使用RAG系统获取论文详情
        paper = rag_system.get_paper_details(paper_id)
        
        if 'error' in paper:
            return jsonify(paper), 404
        
        return jsonify(paper)
        
    except Exception as e:
        logger.error(f"获取论文详情失败: {e}")
        return jsonify({'error': '获取论文详情失败，请稍后重试'}), 500

@app.route('/api/paper/<paper_id>/question', methods=['POST'])
def api_answer_question(paper_id):
    """回答问题API"""
    try:
        data = request.json
        question = data.get('question', '')
        
        if not question:
            return jsonify({'error': '问题不能为空'}), 400
        
        # 使用RAG系统回答问题
        result = rag_system.answer_question(question, paper_id)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"回答问题失败: {e}")
        return jsonify({'error': '回答问题失败，请稍后重试'}), 500

@app.route('/api/agent/ask', methods=['POST'])
def api_agent_ask():
    """Agent问答API - 使用Agent框架回答问题"""
    try:
        data = request.json
        question = data.get('question', '')
        paper_id = data.get('paper_id', None)
        
        if not question:
            return jsonify({'error': '问题不能为空'}), 400
        
        # 使用Agent处理问题
        agent_result = agent.run(question)
        
        return jsonify(agent_result)
        
    except Exception as e:
        logger.error(f"Agent问答失败: {e}")
        return jsonify({'error': 'Agent问答失败，请稍后重试'}), 500

@app.route('/api/add_paper', methods=['POST'])
def api_add_paper():
    """添加论文API"""
    try:
        data = request.json
        url = data.get('url', '')
        
        if not url:
            return jsonify({'error': 'URL不能为空'}), 400
        
        # 使用RAG系统添加论文
        result = rag_system.add_paper_from_url(url)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"添加论文失败: {e}")
        return jsonify({'error': '添加论文失败，请稍后重试'}), 500

@app.route('/api/similar_papers/<paper_id>')
def api_get_similar_papers(paper_id):
    """获取相似论文API"""
    try:
        # 使用RAG系统获取相似论文
        result = rag_system.get_similar_papers(paper_id, top_k=5)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"获取相似论文失败: {e}")
        return jsonify({'error': '获取相似论文失败，请稍后重试'}), 500

if __name__ == '__main__':
    # 确保数据目录存在
    os.makedirs('data', exist_ok=True)
    os.makedirs('data/embeddings', exist_ok=True)
    os.makedirs('data/papers', exist_ok=True)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
