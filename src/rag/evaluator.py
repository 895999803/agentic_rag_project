import os
from src.model.model import LLMModel
from src.model.prompt import get_prompt
import logging

# 配置日志 - 使用项目logs文件夹
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'evaluator.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=LOG_FILE,
    filemode='a',
    encoding='utf-8'
)

def evaluate_answer_quality(question, context, answer, expected_answer=None, prompt_type='answer_evaluation'):
    """
    Evaluate the quality of an answer using prompt-based scoring.
    
    Args:
        question (str): The question asked
        context (list): List of context chunks used for generation
        answer (str): The generated answer to evaluate
        expected_answer (str, optional): Expected answer for comparison
        prompt_type (str): The type of prompt to use for evaluation (default: 'answer_evaluation')
                          Options: 'answer_evaluation', 'chunk_relevance'
    
    Returns:
        dict: Evaluation results with scores and details
    """
    try:
        full_context = "\n\n".join(context)
        
        # 从yaml文件获取prompt模板
        evaluation_prompt = get_prompt(
            prompt_type,
            question=question,
            context=full_context,
            answer=answer,
            query=question,
            chunk=answer
        )
        
        if expected_answer:
            evaluation_prompt += f"""

Expected Answer: {expected_answer}

Use the expected answer to help evaluate correctness."""
        
        logging.info(f"Evaluating answer for question: {question}")
        logging.debug(f"Evaluation prompt: {evaluation_prompt[:200]}...")

        try:
            model = LLMModel()
            evaluation_text = model.call_with_system_prompt(
                system_prompt="You are an expert evaluator that scores answers on a scale of 1-5 based on specific criteria.",
                user_message=evaluation_prompt
            )
            logging.info(f"Answer evaluation completed. ==> {evaluation_text}")
            
            # Parse the JSON response
            import json
            import re
            try:
                # 尝试直接解析
                evaluation_scores = json.loads(evaluation_text)
            except json.JSONDecodeError:
                # 如果直接解析失败，尝试从文本中提取JSON
                logging.warning("Direct JSON parse failed, attempting to extract JSON from response...")
                
                # 查找第一个 { 和最后一个 }
                start_idx = evaluation_text.find('{')
                end_idx = evaluation_text.rfind('}')
                
                if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                    json_str = evaluation_text[start_idx:end_idx+1]
                    try:
                        evaluation_scores = json.loads(json_str)
                        logging.info("Successfully extracted JSON from response")
                    except json.JSONDecodeError:
                        # 尝试修复常见的JSON格式问题
                        # 问题: 重复的JSON块 (如: {"relevance": 5...}\n```json\n{"relevance": 5...}```)
                        # 提取最后一个完整的JSON
                        json_blocks = re.findall(r'\{[^{}]*"[a-z_]+"\s*:\s*\d+(?:,\s*[a-z_]+\s*:\s*\d+)*\}', json_str, re.IGNORECASE)
                        if json_blocks:
                            try:
                                evaluation_scores = json.loads(json_blocks[-1])
                                logging.info("Successfully extracted last JSON block from response")
                            except:
                                raise json.JSONDecodeError("Could not parse extracted JSON", evaluation_text, 0)
                        else:
                            raise json.JSONDecodeError("Could not extract valid JSON", evaluation_text, 0)
                else:
                    raise json.JSONDecodeError("No JSON found in response", evaluation_text, 0)
                
                # Validate scores are in range 1-5
                for key, score in evaluation_scores.items():
                    if not isinstance(score, (int, float)) or score < 1 or score > 5:
                        raise ValueError(f"Invalid score for {key}: {score}")
                
                # Calculate overall score
                total_score = sum(evaluation_scores.values())
                overall_score = total_score / len(evaluation_scores)
                
                # Round to 1 decimal place
                overall_score = round(overall_score, 1)
                
                evaluation_result = {
                    'overall_score': overall_score,
                    'max_score': 5.0,
                    'metric_scores': evaluation_scores,
                    'evaluation_passed': True,
                    'details': f"Answer quality evaluation completed successfully"
                }
                
                logging.info(f"Answer evaluation completed. Overall score: {overall_score}/5.0")
                return evaluation_result
                
            except (json.JSONDecodeError, ValueError) as e:
                logging.error(f"Error parsing evaluation response: {e}")
                logging.error(f"Response text: {evaluation_text}")
                return {
                    'overall_score': 0.0,
                    'max_score': 5.0,
                    'metric_scores': {},
                    'evaluation_passed': False,
                    'details': f"Error parsing evaluation response: {str(e)}"
                }
                
        except Exception as e:
            logging.error(f"Error during answer evaluation: {e}")
            return {
                'overall_score': 0.0,
                'max_score': 5.0,
                'metric_scores': {},
                'evaluation_passed': False,
                'details': f"Error during evaluation: {str(e)}"
            }
            
    except Exception as e:
        logging.error(f"Error during answer evaluation: {e}")
        return {
            'overall_score': 0.0,
            'max_score': 5.0,
            'metric_scores': {},
            'evaluation_passed': False,
            'details': f"Error during evaluation: {str(e)}"
        }

def format_evaluation_display(evaluation_result):
    """
    Format evaluation result for display in Streamlit.
    
    Args:
        evaluation_result (dict): Result from evaluate_answer_quality
    
    Returns:
        str: Formatted display string
    """
    if not evaluation_result['evaluation_passed']:
        return f"Evaluation failed: {evaluation_result['details']}"
    
    overall_score = evaluation_result['overall_score']
    max_score = evaluation_result['max_score']
    
    # Create score bar visualization
    filled_bars = int(overall_score)
    empty_bars = 5 - filled_bars
    score_bar = "█" * filled_bars + "░" * empty_bars
    
    # Determine score text (no emojis)
    if overall_score >= 4.5:
        score_text = "Excellent"
    elif overall_score >= 3.5:
        score_text = "Good"
    elif overall_score >= 2.5:
        score_text = "Fair"
    elif overall_score >= 1.5:
        score_text = "Poor"
    else:
        score_text = "Very Poor"
    
    display_text = f"""
    **Answer Quality Score: {overall_score}/{max_score}** ({score_text})
    
    **Score Breakdown:**
    {score_bar}
    """
    
    # Add individual metric scores if available
    if evaluation_result['metric_scores']:
        display_text += "\n**Individual Metrics:**\n"
        for metric_name, score in evaluation_result['metric_scores'].items():
            display_text += f"- {metric_name}: {score}/5.0\n"
    
    return display_text
