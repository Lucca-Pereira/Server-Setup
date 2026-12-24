FROM python:3.13-slim
RUN pip install --no-cache-dir --root-user-action=ignore python-kasa==0.13.0 aiohttp==3.14.5
COPY app.py /app.py
CMD ["python", "-u", "/app.py"]
