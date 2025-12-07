from neo4j import GraphDatabase
import os
import re

# 复用你的查询
import_nodes_query = """
MERGE (b:Book {id: $book_id})
MERGE (b)-[:HAS_CHUNK]->(c:__Chunk__ {id: $chunk_id})
SET c.text = $text
WITH c
UNWIND $data AS row
MERGE (n:__Entity__ {name: row.entity_name})
SET n:`row.entity_type`, n.description = coalesce(n.description, []) + [row.entity_description]
MERGE (n)<-[:MENTIONS]-(c)
"""

import_relationships_query = """
UNWIND $data AS row
MERGE (s:__Entity__ {name: row.source_entity})
MERGE (t:__Entity__ {name: row.target_entity})
CREATE (s)-[r:RELATIONSHIP {description: row.relationship_description, strength: row.relationship_strength}]->(t)
"""

class Neo4jManager:
    def __init__(self, config):
        self.driver = GraphDatabase.driver(
            config["uri"],
            auth=(config["user"], config["password"])
        )
        self.db_name = config.get("database", "neo4j")

    def close(self):
        self.driver.close()

    # 👇 把你这段代码放在这里，作为类的方法
    def save_nodes(self, book_id, chunk_id, text, nodes):
        with self.driver.session(database=self.db_name) as session:
            for node in nodes:
                # 动态构建带标签的 MERGE 语句
                safe_type = re.sub(r"[^a-zA-Z0-9]", "_", node["entity_type"])
                query = f"""
                MERGE (b:Book {{id: $book_id}})
                MERGE (b)-[:HAS_CHUNK]->(c:__Chunk__ {{id: $chunk_id}})
                SET c.text = $text
                MERGE (n:__Entity__:{safe_type} {{name: $name}})
                SET n.description = coalesce(n.description, []) + [$desc]
                MERGE (n)<-[:MENTIONS]-(c)
                """
                session.run(query, 
                    book_id=book_id,
                    chunk_id=chunk_id,
                    text=text,
                    name=node["entity_name"],
                    desc=node["entity_description"]
                )

    # 你也可以保留 relationships 的处理（类似逻辑）
    def save_relationships(self, relationships):
        with self.driver.session(database=self.db_name) as session:
            for rel in relationships:
                query = """
                MATCH (s:__Entity__ {name: $source})
                MATCH (t:__Entity__ {name: $target})
                CREATE (s)-[r:RELATIONSHIP {
                    description: $desc,
                    strength: $strength
                }]->(t)
                """
                session.run(query,
                    source=rel["source_entity"],
                    target=rel["target_entity"],
                    desc=rel["relationship_description"],
                    strength=rel["relationship_strength"]
                )
