# The Golden Pyramid - Championship Winner (+43.05%)
FROM python:3.11-slim

WORKDIR /app

# Copy base infrastructure
COPY base-bot-template/ /app/base/

# Copy Golden Pyramid strategy
COPY your-strategy-template/ /app/strategy/

# Install dependencies
RUN pip install --no-cache-dir -r /app/strategy/requirements.txt

# Set working directory to strategy
WORKDIR /app/strategy

# Run the bot
CMD ["python", "startup.py"]
