FROM python:3.11-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY simulator.py alarm_scenario.py ./
EXPOSE 502
CMD ["python", "-u", "simulator.py"]
