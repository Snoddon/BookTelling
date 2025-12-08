# ask.py
"""
交互式图谱问答
示例: python ask.py "奥德修斯和谁有父子关系？"
"""

import sys
import yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.neo4j_manager import Neo4jManager
from src.gemini_client import GeminiClient
from src.graph_qa import answer_question


def main():
    if len(sys.argv) < 2:
        print("用法: python ask.py \"你的问题\"")
        sys.exit(1)

    question = " ".join(sys.argv[1:])

    # 加载配置
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 初始化
    gemini = GeminiClient(config["gemini"])
    neo4j = Neo4jManager(config["neo4j"])

    # 问答
    try:
        answer = answer_question(neo4j, gemini, question)
        print(f"\n💬 回答: {answer}")
    finally:
        neo4j.close()


if __name__ == "__main__":
    main()
