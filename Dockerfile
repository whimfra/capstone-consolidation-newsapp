# Use an official Python runtime as the base image.
FROM python:3.12-slim

# Set environment variables to prevent .pyc files and
# ensure stdout/stderr are sent straight to the terminal.
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies required by mysqlclient.
RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    gcc \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory inside the container.
WORKDIR /app

# Copy and install Python dependencies first so Docker can
# cache this layer and avoid reinstalling on code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the project source code.
COPY . .

# Expose the port Django will run on.
EXPOSE 8000

# Run database migrations then start the development server.
CMD ["sh", "-c", \
     "python manage.py migrate && \
      python manage.py runserver 0.0.0.0:8000"]
