# Stage 1: build
# Stage 1: build wheels
FROM python:3.11-slim AS build
WORKDIR /app

# Install build tools only for compiling dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    g++ \
    libomp-dev \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and build wheels
COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip wheel --no-cache-dir -r requirements.txt -w /wheels

# Stage 2: final slim image
FROM python:3.11-slim
WORKDIR /app

# Copy pre-built wheels and install them
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/*

# Copy source code
COPY . /app

# Set PYTHONPATH so 'app' module can be found
ENV PYTHONPATH=/app

# Run training script as module to fix imports
CMD ["python", "-m", "scripts.run_train"]

