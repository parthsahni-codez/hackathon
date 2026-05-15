FROM sandbox-base:latest

# Install Node.js (20.x)
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && rm -rf /var/lib/apt/lists/*

# Ensure npm and node are accessible
RUN node -v && npm -v

# The entrypoint will be defined dynamically by the docker client
# e.g. ["npm", "install"] or ["npm", "run", "build"]
USER sandbox_user
