FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTORCH_NO_CUDA_MEMORY_CACHING=1
ENV OMP_NUM_THREADS=1
ENV MKL_NUM_THREADS=1
ENV TRANSFORMERS_CACHE=/tmp/transformers_cache

# Install additional system dependencies for OpenCV and other tools
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Hugging Face Spaces expects UID 1000. 
# The Playwright image already has a user with UID 1000, so we just use it.
RUN chmod -R 777 /app
USER 1000
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

# Set up working directory in home for better compatibility
WORKDIR $HOME/app

# Copy requirements and install dependencies
COPY --chown=1000 requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers and their dependencies
RUN playwright install chromium

# Copy the application code
COPY --chown=1000 app.py .

# Expose the port
EXPOSE 10000

# Run the application using uvicorn for better performance
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "10000"]
