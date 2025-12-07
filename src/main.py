#!/usr/bin/env python3
"""
BookTelling 主程序入口
支持将书籍按 BOOK 分块，并进一步切分为文本块，逐块调用 Gemini 提取实体与关系，
最终写入 Neo4j。
"""

import os
import sys
import argparse
import yaml
from pathlib import Path
from typing import List

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.book_parser import parse_book, chunk_text
from src.gemini_client import GeminiClient
from src.neo4j_manager import Neo4jManager


def chunk_into_books(text: str) -> List[str]:
    """
    从《奥德赛》文本中提取各个 BOOK 内容（硬编码适配英文版）
    """
    try:
        # 移除前言和脚注
        main_content = text.split("PREFACE TO FIRST EDITION")[2]
        main_content = main_content.split("FOOTNOTES")[0].strip()
        # 按 \nBOOK 切分（保留 "BOOK I", "BOOK II" 等）
        books = main_content.split("\nBOOK")[1:]
        # 重新加上 "BOOK" 前缀以便阅读（非必需）
        books = ["BOOK" + book for book in books]
        return books
    except IndexError:
        print("⚠️ 无法按 'PREFACE TO FIRST EDITION' 和 'FOOTNOTES' 切分文本，返回全文作为单个块")
        return [text]


def main():
    parser = argparse.ArgumentParser(description="BookTelling: 智能书籍分析系统（支持分 BOOK 处理）")
    parser.add_argument("book", help="书籍文件路径（.txt）")
    parser.add_argument("--limit-books", type=int, default=1, help="最多处理多少个 BOOK（默认: 1）")
    args = parser.parse_args()

    # --- 加载配置 ---
    config_path = Path("config.yaml")
    if not config_path.exists():
        print("❌ config.yaml 不存在，请先创建！")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # --- 解析书籍 ---
    try:
        text = parse_book(args.book)
        print(f"📖 已加载书籍: {os.path.basename(args.book)}")
    except Exception as e:
        print(f"❌ 书籍解析失败: {e}")
        sys.exit(1)

    # --- 分 BOOK + 分块 ---
    books = chunk_into_books(text)
    print(f"📚 检测到 {len(books)} 个 BOOK，将处理前 {min(args.limit_books, len(books))} 个")

    chunked_books = []
    for i, book in enumerate(books[:args.limit_books]):
        chunks = chunk_text(book, max_length=1000, overlap=40)
        chunked_books.append(chunks)
        print(f"  → BOOK {i+1}: 切分为 {len(chunks)} 个文本块")

    # --- 初始化服务 ---
    try:
        gemini = GeminiClient(config["gemini"])
        neo4j = Neo4jManager(config["neo4j"])
    except Exception as e:
        print(f"❌ 服务初始化失败: {e}")
        sys.exit(1)

    # --- 逐块分析并存入 Neo4j ---
    total_nodes = 0
    total_rels = 0
    for book_i, book_chunks in enumerate(chunked_books):
        print(f"\n🔍 正在处理 BOOK {book_i + 1}...")
        for chunk_i, chunk in enumerate(book_chunks):
            print(f"  → Chunk {chunk_i + 1}/{len(book_chunks)}")
            try:
                result = gemini.extract_entities(chunk)
                nodes = result.get("nodes", [])
                relationships = result.get("relationships", [])

                # 保存到 Neo4j
                neo4j.save_nodes(
                    book_id=book_i,
                    chunk_id=chunk_i,
                    text=chunk,
                    nodes=nodes
                )
                neo4j.save_relationships(relationships)

                total_nodes += len(nodes)
                total_rels += len(relationships)

            except Exception as e:
                print(f"    ⚠️ 跳过 chunk {chunk_i}（错误: {e}）")
                continue

    neo4j.close()

    # --- 输出统计 ---
    print("\n🎉 分析完成！")
    print(f"✅ 共处理 {len(chunked_books)} 个 BOOK")
    print(f"✅ 共提取 {total_nodes} 个实体节点")
    print(f"✅ 共提取 {total_rels} 条关系")
    print(f"💡 数据已写入 Neo4j（URI: {config['neo4j']['uri']}）")


if __name__ == "__main__":
    main()
