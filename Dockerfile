FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

# System deps for WeasyPrint + general rendering
RUN apt-get update && apt-get install -y --no-install-recommends \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    libpangoft2-1.0-0 \
    libjpeg62-turbo \
    libxml2 \
    libxslt1.1 \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.app.txt ./
RUN pip install --no-cache-dir -r requirements.app.txt

COPY . .

ENV STREAMLIT_SERVER_PORT=7860
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true

EXPOSE 7860

CMD ["sh", "-c", "streamlit run dashboard/streamlit_app.py --server.port ${PORT:-7860} --server.address 0.0.0.0"]

