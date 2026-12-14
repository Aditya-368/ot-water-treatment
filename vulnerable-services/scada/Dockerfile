FROM python:3.11-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Compose retains its historical 3000 endpoint; ECS uses 3002 because
# Wireshark exposes 3000 internally in the same awsvpc task namespace.
EXPOSE 3000 3002
CMD ["python", "-u", "app.py"]
