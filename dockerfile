FROM python:3.13-slim

WORKDIR /src

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY src/ .

CMD ["python", "pipeline.py"] 