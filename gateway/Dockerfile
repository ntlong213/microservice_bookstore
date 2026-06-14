FROM python:3.11-slim
WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc \
    nginx \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .

# Setup Nginx configuration
RUN rm -f /etc/nginx/conf.d/default.conf && \
    cp nginx.conf /etc/nginx/conf.d/default.conf && \
    rm -f /etc/nginx/sites-enabled/default

# Setup start script
RUN chmod +x start.sh

# Expose port for Nginx
EXPOSE 80

CMD ["./start.sh"]
