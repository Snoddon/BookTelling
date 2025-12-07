# ~/booktelling/src/book_parser.py

import re
from typing import List

def parse_book(file_path: str) -> str:
    """读取书籍文本文件"""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def chunk_text(
    text: str,
    max_length: int = 1000,
    overlap: int = 50
) -> List[str]:
    """
    将文本切分为重叠块，尽量在句子边界处断开。
    
    Args:
        text: 输入文本
        max_length: 每块最大字符数（默认 1000）
        overlap: 块之间重叠字符数（默认 50）
    
    Returns:
        List[str]: 文本块列表
    """
    if not text.strip():
        return []
    
    if len(text) <= max_length:
        return [text.strip()]
    
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = min(start + max_length, text_len)
        chunk = text[start:end]
        
        # 如果还没到结尾，尝试在合理位置截断
        if end < text_len:
            # 优先找句号、问号、感叹号
            sentence_end = -1
            for delimiter in [".", "!", "?"]:
                pos = chunk.rfind(delimiter)
                if pos > sentence_end:
                    sentence_end = pos
            
            # 如果没找到，再找换行或空格
            if sentence_end == -1:
                pos_newline = chunk.rfind("\n")
                pos_space = chunk.rfind(" ")
                sentence_end = max(pos_newline, pos_space)
            
            # 确保不会切得太短（至少保留一半长度）
            if sentence_end != -1 and sentence_end > max_length // 2:
                chunk = chunk[:sentence_end + 1]
                next_start = start + sentence_end + 1
            else:
                next_start = start + max_length - overlap
        else:
            next_start = end
        
        chunks.append(chunk.strip())
        start = next_start
    
    # 过滤空块
    return [c for c in chunks if c]
