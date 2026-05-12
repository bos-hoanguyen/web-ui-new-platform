FROM python:3.11-slim

ARG APP_USER=appuser
ARG APP_UID=1000
ARG APP_GID=1000
ARG API_HOST=0.0.0.0
ARG API_PORT=8082

ENV API_HOST=${API_HOST}
ENV API_PORT=${API_PORT}

# Set working directory
WORKDIR /script

# Install minimal dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    git \
    openssh-client \
    telnet \
    inotify-tools \
    sudo \
    && rm -rf /var/lib/apt/lists/*

# Pre-trust GitHub SSH host keys so git-fetch/pull work inside the container.
RUN mkdir -p /etc/ssh && \
    ssh-keyscan -t rsa,ecdsa,ed25519 github.com >> /etc/ssh/ssh_known_hosts 2>/dev/null

# Create user, grant passwordless sudo, and add to sudoers.
RUN groupadd -g ${APP_GID} ${APP_USER} && \
    useradd -m -u ${APP_UID} -g ${APP_GID} -s /bin/bash ${APP_USER} && \
    echo "${APP_USER} ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

# Copy requirements and install Python packages
COPY docker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Switch to runtime user.
USER ${APP_USER}

# Expose port
EXPOSE ${API_PORT}

# Run the application
CMD ["sh", "-c", "uvicorn execute:app --host ${API_HOST} --port ${API_PORT}"]
