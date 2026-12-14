FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir "flask==3.1.1" "flask-cors==5.0.0"

COPY app.py .
COPY templates/ templates/

EXPOSE 5000

CMD ["python", "-u", "app.py"]
