FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY portfolio ./portfolio
COPY profile ./profile
COPY static ./static
RUN useradd --create-home app && chown -R app /app
USER app
ENV TRUST_PROXY=1
EXPOSE 8000
CMD ["uvicorn", "portfolio.api:app", "--host", "0.0.0.0", "--port", "8000"]
