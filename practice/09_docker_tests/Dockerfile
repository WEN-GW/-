# 用 slim 版基础镜像：几百 MB，比完整版小一个数量级
FROM python:3.12-slim

# 不生成 .pyc、日志不缓冲（容器里日志要立刻看到，不然 docker logs 会延时）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 先只拷依赖清单再装包：这样改代码时 Docker 能命中缓存，不用重装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 容器内必须监听 0.0.0.0，监听 127.0.0.1 的话宿主机访问不到（最常见的坑）
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
