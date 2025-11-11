#!/bin/bash

# Deployment script for Document Text Processor API

echo "🚀 Document Text Processor API Deployment"
echo "========================================"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

echo "✅ Docker is running"

# Function to deploy with Docker Compose
deploy_local() {
    echo "🐳 Deploying with Docker Compose..."
    docker-compose down
    docker-compose up --build -d
    echo "✅ Local deployment complete!"
    echo "🌐 API available at: http://localhost:8090"
    echo "📚 Swagger UI: http://localhost:8090/swagger/"
}

# Function to deploy to Railway
deploy_railway() {
    echo "🚂 Deploying to Railway..."
    
    # Check if Railway CLI is installed
    if ! command -v railway &> /dev/null; then
        echo "❌ Railway CLI not found. Installing..."
        npm install -g @railway/cli
    fi
    
    # Login to Railway
    echo "🔐 Logging into Railway..."
    railway login --browserless
    
    # Deploy
    echo "🚀 Deploying to Railway..."
    railway up
    
    echo "✅ Railway deployment initiated!"
    echo "🌐 Check your Railway dashboard for the deployment URL"
}

# Function to show help
show_help() {
    echo "Usage: ./deploy.sh [option]"
    echo ""
    echo "Options:"
    echo "  local     Deploy locally with Docker Compose"
    echo "  railway   Deploy to Railway"
    echo "  help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./deploy.sh local"
    echo "  ./deploy.sh railway"
}

# Main script logic
case "${1:-help}" in
    "local")
        deploy_local
        ;;
    "railway")
        deploy_railway
        ;;
    "help"|*)
        show_help
        ;;
esac
