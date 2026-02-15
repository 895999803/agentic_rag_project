import os
import psycopg2
from pgvector.psycopg2 import register_vector
from src.config import DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME, COLLECTION_NAME, EMBEDDING_DIMENSION, CHUNKS_TABLE_NAME
from typing import List, Dict, Any
import logging

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'database.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=LOG_FILE,
    filemode='a',
    encoding='utf-8'
)

def get_db_connection():
    try:
        conn = psycopg2.connect(
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            options="-c client_encoding=utf8"
        )
        register_vector(conn)
        logging.info("Successfully connected to the database.")
        return conn
    except Exception as e:
        logging.error(f"Database connection failed: {e}")
        # 如果连接失败，返回None而不是抛出异常
        return None

def setup_database():
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            logging.warning("Database connection failed, skipping database setup.")
            return
            
        cur = conn.cursor()

        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        conn.commit()
        logging.info("pgvector extension ensured.")

        # Check if papers table exists
        cur.execute(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{COLLECTION_NAME}');")
        table_exists = cur.fetchone()[0]

        if table_exists:
            logging.info(f"Table {COLLECTION_NAME} already exists. Skipping table creation.")
        else:
            # Create papers table if it doesn't exist
            logging.info(f"EMBEDDING_DIMENSION is set to: {EMBEDDING_DIMENSION}")
            cur.execute(f"""
                CREATE TABLE {COLLECTION_NAME} (
                    id serial PRIMARY KEY,
                    paper_id VARCHAR(255) UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    authors TEXT,
                    abstract TEXT,
                    publish_date TEXT,
                    categories TEXT,
                    url TEXT,
                    title_embedding vector({EMBEDDING_DIMENSION}),
                    abstract_embedding vector({EMBEDDING_DIMENSION}),
                    authors_embedding vector({EMBEDDING_DIMENSION}),
                    combined_embedding vector({EMBEDDING_DIMENSION}),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
            logging.info(f"Table {COLLECTION_NAME} created with {EMBEDDING_DIMENSION} dimensions.")

        # Check if chunks table exists
        cur.execute(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{CHUNKS_TABLE_NAME}');")
        chunks_table_exists = cur.fetchone()[0]

        if chunks_table_exists:
            logging.info(f"Table {CHUNKS_TABLE_NAME} already exists. Skipping chunks table creation.")
        else:
            # Create chunks table for storing PDF chunks with embeddings
            cur.execute(f"""
                CREATE TABLE {CHUNKS_TABLE_NAME} (
                    id serial PRIMARY KEY,
                    paper_id VARCHAR(255) NOT NULL,
                    chunk_id VARCHAR(255) UNIQUE NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector({EMBEDDING_DIMENSION}),
                    authors TEXT,
                    categories TEXT,
                    publish_date TEXT,
                    page_estimate INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            # Create index for fast similarity search
            cur.execute(f"""
                CREATE INDEX idx_{CHUNKS_TABLE_NAME}_embedding 
                ON {CHUNKS_TABLE_NAME} USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            conn.commit()
            logging.info(f"Table {CHUNKS_TABLE_NAME} created with {EMBEDDING_DIMENSION} dimensions.")

        # Verify tables
        cur.execute(f"SELECT COUNT(*) FROM {COLLECTION_NAME};")
        count = cur.fetchone()[0]
        logging.info(f"Table {COLLECTION_NAME} has {count} rows after setup.")

        cur.execute(f"SELECT COUNT(*) FROM {CHUNKS_TABLE_NAME};")
        chunks_count = cur.fetchone()[0]
        logging.info(f"Table {CHUNKS_TABLE_NAME} has {chunks_count} rows after setup.")

        cur.close()
    except Exception as e:
        logging.error(f"Database setup failed: {e}")
        raise
    finally:
        if conn:
            conn.close()

class Database:
    def __init__(self):
        setup_database()
    
    def save_paper(self, paper_data: Dict[str, Any]):
        """保存论文数据到数据库"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                logging.error("Database connection failed")
                return False
                
            cur = conn.cursor()

            # Check if paper already exists
            cur.execute(f"SELECT paper_id FROM {COLLECTION_NAME} WHERE paper_id = %s;", (paper_data.get('paper_id'),))
            existing = cur.fetchone()
            
            if existing:
                logging.info(f"Paper already exists in database: {paper_data.get('paper_id')}")
                return False

            # Insert paper data
            cur.execute(f"""
                INSERT INTO {COLLECTION_NAME} 
                (paper_id, title, authors, abstract, publish_date, categories, url)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                paper_data.get('paper_id'),
                paper_data.get('title', ''),
                paper_data.get('authors', ''),
                paper_data.get('abstract', ''),
                paper_data.get('publish_date', ''),
                ', '.join(paper_data.get('categories', [])),
                paper_data.get('url', '')
            ))
            conn.commit()
            logging.info(f"Paper saved to database: {paper_data.get('paper_id')}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to save paper: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            if conn:
                conn.close()
    
    def load_all_papers(self) -> List[Dict[str, Any]]:
        """加载所有论文数据"""
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            
            cur.execute(f"SELECT paper_id, title, authors, abstract, publish_date, categories, url FROM {COLLECTION_NAME};")
            rows = cur.fetchall()
            
            papers = []
            for row in rows:
                paper = {
                    'paper_id': row[0],
                    'title': row[1],
                    'authors': row[2],
                    'abstract': row[3],
                    'publish_date': row[4],
                    'categories': row[5].split(', ') if row[5] else [],
                    'url': row[6]
                }
                papers.append(paper)
            
            return papers
            
        except Exception as e:
            logging.error(f"Failed to load papers: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    def search_papers(self, query: str) -> List[Dict[str, Any]]:
        """搜索论文"""
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            query_lower = query.lower()
            
            cur.execute(f"""
                SELECT paper_id, title, authors, abstract, publish_date, categories, url
                FROM {COLLECTION_NAME}
                WHERE LOWER(title) LIKE %s OR LOWER(authors) LIKE %s OR LOWER(abstract) LIKE %s
                ORDER BY publish_date DESC;
            """, (f'%{query_lower}%', f'%{query_lower}%', f'%{query_lower}%'))
            
            rows = cur.fetchall()
            papers = []
            for row in rows:
                paper = {
                    'paper_id': row[0],
                    'title': row[1],
                    'authors': row[2],
                    'abstract': row[3],
                    'publish_date': row[4],
                    'categories': row[5].split(', ') if row[5] else [],
                    'url': row[6]
                }
                papers.append(paper)
            
            return papers
            
        except Exception as e:
            logging.error(f"Failed to search papers: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    def get_paper_by_id(self, paper_id: str) -> Dict[str, Any]:
        """根据ID获取论文"""
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            
            cur.execute(f"""
                SELECT paper_id, title, authors, abstract, publish_date, categories, url
                FROM {COLLECTION_NAME}
                WHERE paper_id = %s;
            """, (paper_id,))
            
            row = cur.fetchone()
            if row:
                paper = {
                    'paper_id': row[0],
                    'title': row[1],
                    'authors': row[2],
                    'abstract': row[3],
                    'publish_date': row[4],
                    'categories': row[5].split(', ') if row[5] else [],
                    'url': row[6]
                }
                return paper
            return None
            
        except Exception as e:
            logging.error(f"Failed to get paper by ID: {e}")
            return None
        finally:
            if conn:
                conn.close()
    
    def update_paper_embeddings(self, paper_id: str, embeddings: Dict[str, List[float]]):
        """更新论文的embedding"""
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            
            cur.execute(f"""
                UPDATE {COLLECTION_NAME}
                SET title_embedding = %s, abstract_embedding = %s, authors_embedding = %s, combined_embedding = %s
                WHERE paper_id = %s;
            """, (
                embeddings.get('title_embedding'),
                embeddings.get('abstract_embedding'),
                embeddings.get('authors_embedding'),
                embeddings.get('combined_embedding'),
                paper_id
            ))
            conn.commit()
            logging.info(f"Updated embeddings for paper: {paper_id}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to update embeddings: {e}")
            return False
        finally:
            if conn:
                conn.close()
    
    def get_paper_embeddings(self, paper_id: str) -> Dict[str, List[float]]:
        """获取论文的embedding"""
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            
            cur.execute(f"""
                SELECT title_embedding, abstract_embedding, authors_embedding, combined_embedding
                FROM {COLLECTION_NAME}
                WHERE paper_id = %s;
            """, (paper_id,))
            
            row = cur.fetchone()
            if row:
                return {
                    'title_embedding': row[0] if row[0] else [],
                    'abstract_embedding': row[1] if row[1] else [],
                    'authors_embedding': row[2] if row[2] else [],
                    'combined_embedding': row[3] if row[3] else []
                }
            return {}
            
        except Exception as e:
            logging.error(f"Failed to get embeddings: {e}")
            return {}
        finally:
            if conn:
                conn.close()
    
    def search_similar_papers(self, query_embedding: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索相似的论文"""
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            
            cur.execute(f"""
                SELECT paper_id, title, authors, abstract, publish_date, categories, url,
                       combined_embedding <=> %s::vector AS distance
                FROM {COLLECTION_NAME}
                WHERE combined_embedding IS NOT NULL
                ORDER BY distance
                LIMIT %s;
            """, (query_embedding, top_k))
            
            rows = cur.fetchall()
            papers = []
            for row in rows:
                paper = {
                    'paper_id': row[0],
                    'title': row[1],
                    'authors': row[2],
                    'abstract': row[3],
                    'publish_date': row[4],
                    'categories': row[5].split(', ') if row[5] else [],
                    'url': row[6],
                    'similarity': 1.0 - row[7]  # Convert distance to similarity
                }
                papers.append(paper)
            
            return papers
            
        except Exception as e:
            logging.error(f"Failed to search similar papers: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    # ========== Chunks 表操作方法 ==========
    
    def check_chunks_exists(self, paper_id: str) -> bool:
        """检查指定论文的chunks是否已注入数据库"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return False
            
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) FROM {CHUNKS_TABLE_NAME} WHERE paper_id = %s;", (paper_id,))
            count = cur.fetchone()[0]
            return count > 0
            
        except Exception as e:
            logging.error(f"Failed to check chunks existence: {e}")
            return False
        finally:
            if conn:
                conn.close()
    
    def get_chunks_count(self, paper_id: str) -> int:
        """获取指定论文的chunks数量"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return 0
            
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) FROM {CHUNKS_TABLE_NAME} WHERE paper_id = %s;", (paper_id,))
            count = cur.fetchone()[0]
            return count
            
        except Exception as e:
            logging.error(f"Failed to get chunks count: {e}")
            return 0
        finally:
            if conn:
                conn.close()
    
    def save_chunk(self, chunk_data: Dict[str, Any]) -> bool:
        """保存单个chunk到数据库"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                logging.error("Database connection failed")
                return False
            
            cur = conn.cursor()
            
            # 检查是否已存在
            cur.execute(f"SELECT chunk_id FROM {CHUNKS_TABLE_NAME} WHERE chunk_id = %s;", 
                       (chunk_data.get('chunk_id'),))
            existing = cur.fetchone()
            
            if existing:
                logging.info(f"Chunk already exists: {chunk_data.get('chunk_id')}")
                return False
            
            # 插入chunk数据
            cur.execute(f"""
                INSERT INTO {CHUNKS_TABLE_NAME} 
                (paper_id, chunk_id, content, embedding, authors, categories, publish_date, page_estimate)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                chunk_data.get('paper_id'),
                chunk_data.get('chunk_id'),
                chunk_data.get('content', ''),
                chunk_data.get('embedding'),
                chunk_data.get('authors', ''),
                chunk_data.get('categories', ''),
                chunk_data.get('publish_date', ''),
                chunk_data.get('page_estimate', 0)
            ))
            conn.commit()
            logging.info(f"Chunk saved to database: {chunk_data.get('chunk_id')}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to save chunk: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            if conn:
                conn.close()
    
    def save_chunks_batch(self, chunks_data: List[Dict[str, Any]]) -> int:
        """批量保存chunks到数据库"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return 0
            
            cur = conn.cursor()
            saved_count = 0
            
            for chunk_data in chunks_data:
                # 检查是否已存在
                cur.execute(f"SELECT chunk_id FROM {CHUNKS_TABLE_NAME} WHERE chunk_id = %s;", 
                           (chunk_data.get('chunk_id'),))
                existing = cur.fetchone()
                
                if not existing:
                    cur.execute(f"""
                        INSERT INTO {CHUNKS_TABLE_NAME} 
                        (paper_id, chunk_id, content, embedding, authors, categories, publish_date, page_estimate)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        chunk_data.get('paper_id'),
                        chunk_data.get('chunk_id'),
                        chunk_data.get('content', ''),
                        chunk_data.get('embedding'),
                        chunk_data.get('authors', ''),
                        chunk_data.get('categories', ''),
                        chunk_data.get('publish_date', ''),
                        chunk_data.get('page_estimate', 0)
                    ))
                    saved_count += 1
            
            conn.commit()
            logging.info(f"Saved {saved_count} chunks to database")
            return saved_count
            
        except Exception as e:
            logging.error(f"Failed to save chunks batch: {e}")
            import traceback
            traceback.print_exc()
            return 0
        finally:
            if conn:
                conn.close()
    
    def get_chunks_by_paper(self, paper_id: str) -> List[Dict[str, Any]]:
        """获取指定论文的所有chunks"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return []
            
            cur = conn.cursor()
            cur.execute(f"""
                SELECT chunk_id, content, authors, categories, publish_date, page_estimate
                FROM {CHUNKS_TABLE_NAME}
                WHERE paper_id = %s
                ORDER BY page_estimate, chunk_id;
            """, (paper_id,))
            
            rows = cur.fetchall()
            chunks = []
            for row in rows:
                # 获取embedding但不直接返回，只返回必要信息
                chunk_id = row[0]
                embedding = self.get_chunk_embedding(chunk_id)
                
                chunks.append({
                    'chunk_id': chunk_id,
                    'content': row[1],
                    'authors': row[2],
                    'categories': row[3],
                    'publish_date': row[4],
                    'page_estimate': row[5],
                    'embedding': embedding
                })
            
            return chunks
            
        except Exception as e:
            logging.error(f"Failed to get chunks by paper: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            if conn:
                conn.close()
    
    def get_chunk_embedding(self, chunk_id: str) -> List[float]:
        """获取单个chunk的embedding"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return []
            
            cur = conn.cursor()
            cur.execute(f"""
                SELECT embedding FROM {CHUNKS_TABLE_NAME}
                WHERE chunk_id = %s;
            """, (chunk_id,))
            
            row = cur.fetchone()
            # 检查row是否存在且不为None
            if row is not None:
                embedding = row[0]
                # 检查embedding是否存在且不是None
                if embedding is not None:
                    # 将pgvector向量转换为列表
                    if hasattr(embedding, 'tolist'):
                        return embedding.tolist()
                    return list(embedding)
            return []
            
        except Exception as e:
            logging.error(f"Failed to get chunk embedding: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    def search_similar_chunks(self, query_embedding: List[float], paper_id: str = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索相似的chunks"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return []
            
            cur = conn.cursor()
            
            if paper_id:
                # 只搜索指定论文的chunks
                cur.execute(f"""
                    SELECT chunk_id, content, authors, categories, publish_date, page_estimate,
                           embedding <=> %s::vector AS distance
                    FROM {CHUNKS_TABLE_NAME}
                    WHERE paper_id = %s AND embedding IS NOT NULL
                    ORDER BY distance
                    LIMIT %s;
                """, (query_embedding, paper_id, top_k))
            else:
                # 搜索所有chunks
                cur.execute(f"""
                    SELECT chunk_id, content, authors, categories, publish_date, page_estimate,
                           embedding <=> %s::vector AS distance
                    FROM {CHUNKS_TABLE_NAME}
                    WHERE embedding IS NOT NULL
                    ORDER BY distance
                    LIMIT %s;
                """, (query_embedding, top_k))
            
            rows = cur.fetchall()
            chunks = []
            for row in rows:
                chunks.append({
                    'chunk_id': row[0],
                    'content': row[1],
                    'authors': row[2],
                    'categories': row[3],
                    'publish_date': row[4],
                    'page_estimate': row[5],
                    'similarity': 1.0 - row[6]  # Convert distance to similarity
                })
            
            return chunks
            
        except Exception as e:
            logging.error(f"Failed to search similar chunks: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    def delete_chunks_by_paper(self, paper_id: str) -> bool:
        """删除指定论文的所有chunks"""
        conn = None
        try:
            conn = get_db_connection()
            if conn is None:
                return False
            
            cur = conn.cursor()
            cur.execute(f"DELETE FROM {CHUNKS_TABLE_NAME} WHERE paper_id = %s;", (paper_id,))
            deleted_count = cur.rowcount
            conn.commit()
            logging.info(f"Deleted {deleted_count} chunks for paper: {paper_id}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to delete chunks: {e}")
            return False
        finally:
            if conn:
                conn.close()
