#!/bin/bash
NEO4J_DIR="$HOME/neo4j"

if [ ! -d "$NEO4J_DIR" ]; then
  echo "❌ Neo4j 未安装！请先安装 Neo4j。"
  exit 1
fi

# 启动 Neo4j（如果未运行）
if ! pgrep -f neo4j > /dev/null; then
  echo "🚀 启动 Neo4j..."
  nohup $NEO4J_DIR/bin/neo4j console > neo4j.log 2>&1 &
  sleep 30
fi

# 尝试修改密码（忽略错误，可能已设置）
echo "🔑 设置 Neo4j 密码为 'booktelling'..."
$NEO4J_DIR/bin/cypher-shell -u neo4j -p neo4j "ALTER USER neo4j SET PASSWORD 'BookTelling';" 2>/dev/null && \
  echo "✅ 密码设置成功" || \
  echo "ℹ️ 密码可能已设置或 Neo4j 未就绪"

echo "💡 访问 http://<your-ec2-public-ip>:7474 查看图谱（需开安全组）"
