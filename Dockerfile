FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m app
USER app
CMD streamlit run app.py --server.port=${PORT:-8080} --server.address=0.0.0.0
