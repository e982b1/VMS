FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 升级 pip 并配置国内镜像源
RUN pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

COPY requirements.txt .
# 安装依赖（使用国内镜像源）
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads

# 创建启动脚本
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh
# RUN python init_db.py
EXPOSE 8000

ENTRYPOINT ["/docker-entrypoint.sh"]
# 使用 uvicorn 的 --limit-concurrency 和 --body-size 参数支持大文件
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--limit-concurrency", "100", "--body-size", "104857600"]
