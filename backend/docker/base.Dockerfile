FROM ubuntu:22.04

# Install basic requirements
RUN apt-get update && apt-get install -y \
    curl \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Add a non-root user for safe execution
RUN useradd -ms /bin/bash sandbox_user
WORKDIR /workspace

# Set default limits
# These should be strictly enforced by the docker client
ENV PAGER=cat
