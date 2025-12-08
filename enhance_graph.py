#!/usr/bin/env python3
"""
仅执行图谱增强：对已存在的 Neo4j 图谱进行实体/关系摘要
适用于 main.py 已运行完毕的场景
"""

import sys
from pathlib import Path
import yaml

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from src.neo4j_manager import Neo4jManager
from src.gemini_client import GeminiClient
from src.graph_enhancer import summarize_duplicate_entities, summarize_duplicate_relationships


def main():
    # 加载配置
    config_path = Path("config.yaml")
    if not config_path.exists():
        print("❌ config.yaml 不存在，请确保已配置")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 初始化服务
    try:
        gemini = GeminiClient(config["gemini"])
        neo4j = Neo4jManager(config["neo4j"])
        print("✅ 已连接到 Neo4j 和 Gemini")
    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        sys.exit(1)

    # 执行增强
    print("\n✨ 开始图谱增强（仅摘要，不重新提取）...")
    summarize_duplicate_entities(neo4j, gemini)
    summarize_duplicate_relationships(neo4j, gemini)

    neo4j.close()
    print("\n🎉 图谱增强完成！数据已更新至 Neo4j")


if __name__ == "__main__":
    main()
