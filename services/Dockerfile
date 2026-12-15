FROM python:3.12-slim
WORKDIR /app
COPY requirements.lock .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.lock
COPY . .
CMD ["uvicorn","main:app","--host","0.0.0.0","--no-access-log"]
