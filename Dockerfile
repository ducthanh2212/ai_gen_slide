# Base image với Python 3.12
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Copy file requirements và cài dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ source code
COPY . .

# Expose port cho API
EXPOSE 8000

# Lệnh khởi chạy API bằng uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
