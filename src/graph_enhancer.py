# src/graph_enhancer.py
"""
图谱增强模块：对重复的实体描述和关系进行 LLM 摘要合并
"""

from typing import List, Dict, Any
from src.gemini_client import GeminiClient
from src.neo4j_manager import Neo4jManager


def summarize_duplicate_entities(neo4j: Neo4jManager, gemini: GeminiClient) -> None:
    """
    找出具有多条 description 的实体，用 Gemini 合并为 summary
    """
    print("📝 正在汇总重复实体描述...")
    with neo4j.driver.session() as session:
        # 获取所有有多个描述的实体
        result = session.run("""
            MATCH (e:__Entity__)
            WHERE size(e.description) > 1
            RETURN e.name AS name, e.description AS descriptions
        """)
        candidates = [record.data() for record in result]

        for cand in candidates:
            name = cand["name"]
            descs = cand["descriptions"]
            prompt = (
                f"请将以下关于 '{name}' 的多条描述合并为一段简洁、连贯的中文总结（50字以内）：\n"
                + "\n".join(f"- {d}" for d in descs)
            )
            try:
                #summary = gemini.generate_content(prompt).text.strip()
                summary = gemini.generate_text(prompt)
                # 写回 Neo4j
                session.run("""
                    MATCH (e:__Entity__ {name: $name})
                    SET e.summary = $summary
                """, name=name, summary=summary)
                print(f"  → 已汇总实体: {name}")
            except Exception as e:
                print(f"  ⚠️ 汇总失败 ({name}): {e}")


def summarize_duplicate_relationships(neo4j: Neo4jManager, gemini: GeminiClient) -> None:
    """
    找出同一对实体间的多条关系描述，合并为一条 SUMMARIZED_RELATIONSHIP
    """
    print("🔗 正在汇总重复关系描述...")
    with neo4j.driver.session() as session:
        # 获取重复关系对（无向，避免双向重复）
        result = session.run("""
            MATCH (s:__Entity__)-[r:RELATIONSHIP]-(t:__Entity__)
            WHERE id(s) < id(t)
            WITH s.name AS src, t.name AS tgt, collect(r.description) AS descs
            WHERE size(descs) > 1
            RETURN src, tgt, descs
        """)
        candidates = [record.data() for record in result]

        for cand in candidates:
            src, tgt, descs = cand["src"], cand["tgt"], cand["descs"]
            prompt = (
                f"请将以下关于 '{src}' 和 '{tgt}' 之间关系的描述合并为一句简洁中文总结（20字以内）：\n"
                + "\n".join(f"- {d}" for d in descs)
            )
            try:
                #summary = gemini.generate_content(prompt).text.strip()
                summary = gemini.generate_text(prompt)
                # 创建新关系（保留原 RELATIONSHIP，新增摘要关系）
                session.run("""
                    MATCH (s:__Entity__ {name: $src}), (t:__Entity__ {name: $tgt})
                    MERGE (s)-[:SUMMARIZED_RELATIONSHIP {summary: $summary}]->(t)
                """, src=src, tgt=tgt, summary=summary)
                print(f"  → 已汇总关系: {src} ↔ {tgt}")
            except Exception as e:
                print(f"  ⚠️ 关系汇总失败 ({src}-{tgt}): {e}")
