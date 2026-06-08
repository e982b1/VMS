# v3 - with init_db
FROM python:3.11-alpine

WORKDIR /app

RUN apk add --no-cache mysql-client gcc musl-dev python3-dev libffi-dev openssl-dev

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

# 复制并运行初始化脚本
RUN mkdir -p uploads

EXPOSE 8000

# 使用启动脚本，先初始化数据库再启动服务
COPY docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
