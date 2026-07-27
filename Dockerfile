ARG NODE_IMAGE=node:20-alpine
ARG PYTHON_IMAGE=python:3.7-slim

FROM ${NODE_IMAGE} AS frontend-builder
WORKDIR /app/frontend
RUN npm config set registry https://registry.npmmirror.com
COPY frontend/package*.json ./
RUN npm install --legacy-peer-deps
COPY frontend/ ./
RUN npm run build


FROM ${PYTHON_IMAGE} AS backend

RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/* \
    && rm /etc/nginx/sites-enabled/default

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY backend/ .

COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

COPY nginx.conf /etc/nginx/conf.d/default.conf

RUN mkdir -p uploads

COPY docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 80

ENTRYPOINT ["/entrypoint.sh"]
