# src/graph_qa.py
"""
基于知识图谱的问答系统
支持关系查询（如父子、朋友、敌对等）
"""

from typing import List, Dict, Any
import re
from src.gemini_client import GeminiClient
from src.neo4j_manager import Neo4jManager


def parse_question_to_query(gemini: GeminiClient, question: str) -> Dict[str, Any]:
    prompt = f"""你是一个知识图谱查询解析器。请从以下问题中严格提取：
- 主语实体（subject）：只写名字，不要加“谁”、“什么”等
- 关系关键词（relation_keyword）：用中文概括关系，如“父子”、“朋友”、“杀死”

要求：
- 必须输出合法 JSON
- 不要包含任何其他文字
- 如果不确定，relation_keyword 写“相关”

问题: {question}

输出格式:
{{"subject": "奥德修斯", "relation_keyword": "父子"}}
"""
    response = gemini.generate_text(prompt, max_tokens=100)
    # 调试：打印实际返回
    print(f"🤖 LLM 响应: {repr(response)}")
    
    # 清理可能的 Markdown 包裹
    import re
    clean_response = re.sub(r"^```(?:json)?\s*|\s*```$", "", response, flags=re.MULTILINE).strip()
    
    if not clean_response.startswith("{"):
        raise ValueError(f"LLM 未返回 JSON，原始响应: {response}")
    
    try:
        import json
        return json.loads(clean_response)
    except Exception as e:
        raise ValueError(f"JSON 解析失败。响应: {response} | 错误: {e}")


def query_relationships(neo4j: Neo4jManager, subject: str, keyword: str) -> List[Dict]:
    """
    在 Neo4j 中模糊匹配关系描述（支持 summary 或 description）
    """
    with neo4j.driver.session() as session:
        # 同时查原始关系和摘要关系
        result = session.run("""
        MATCH (s:__Entity__ {{name: $subject}})-[r]->(t:__Entity__)
        WHERE 
          ANY(desc IN [r.description, r.summary] WHERE desc IS NOT NULL AND toLower(desc) CONTAINS toLower($keyword))
          OR toLower(type(r)) CONTAINS toLower($keyword)
        RETURN t.name AS target, 
               COALESCE(r.summary, r.description) AS rel_desc,
               type(r) AS rel_type
        """, subject=subject, keyword=keyword)
        return [record.data() for record in result]


def generate_answer(gemini: GeminiClient, question: str, results: List[Dict]) -> str:
    """
    用 LLM 将查询结果转为自然语言回答
    """
    if not results:
        return "抱歉，知识图谱中没有找到相关信息。"

    facts = "\n".join([
        f"- {r['target']}（关系：{r['rel_desc'] or r['rel_type']}）"
        for r in results[:5]  # 最多5条
    ])
    prompt = f"""根据以下事实，用中文简洁回答问题：

问题: {question}

事实:
{facts}

回答要求：
- 只回答问题，不要解释过程
- 如果有多人，用顿号连接
- 不要出现“根据事实”等字眼
"""
    return gemini.generate_text(prompt, max_tokens=128)


def answer_question(neo4j: Neo4jManager, gemini: GeminiClient, question: str) -> str:
    """
    端到端问答主函数
    """
    print(f"❓ 问题: {question}")
    
    # 1. 解析问题
    parsed = parse_question_to_query(gemini, question)
    subject = parsed["subject"]
    keyword = parsed["relation_keyword"]
    print(f"🔍 解析: 主语={subject}, 关系关键词={keyword}")

    # 2. 查询图谱
    results = query_relationships(neo4j, subject, keyword)
    print(f"📊 找到 {len(results)} 条相关关系")

    # 3. 生成回答
    answer = generate_answer(gemini, question, results)
    return answer
