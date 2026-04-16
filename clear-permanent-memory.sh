#!/bin/bash

# Stop and remove containers with "mainframe-code-ai-assistant-api" in their name
docker ps -a --filter "name=mainframe-code-ai-assistant-api" --format "{{.ID}}" | while read -r cid; do
    echo "Stopping container $cid..."
    docker stop "$cid"
    echo "Removing container $cid..."
    docker rm "$cid"
done

# Remove the docker volume "mainframe-code-ai-assistant_chroma_memory"
if docker volume ls --format "{{.Name}}" | grep -q "^mainframe-code-ai-assistant_chroma_memory$"; then
    echo "Removing volume mainframe-code-ai-assistant_chroma_memory..."
    docker volume rm mainframe-code-ai-assistant_chroma_memory
else
    echo "Volume mainframe-code-ai-assistant_chroma_memory does not exist."
fi