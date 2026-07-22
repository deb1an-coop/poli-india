FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x entrypoint.sh

# Railway injects $PORT at runtime; default given for local `docker run`.
ENV PORT=8000
EXPOSE 8000

CMD ["./entrypoint.sh"]
