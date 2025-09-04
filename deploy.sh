#!/bin/bash
# Privacy-First Platform Deployment Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
ENVIRONMENT=${1:-development}
COMPOSE_FILE="docker-compose.yml"
PROD_COMPOSE_FILE="docker-compose.prod.yml"

echo -e "${BLUE}🚀 Privacy-First Platform Deployment${NC}"
echo -e "${BLUE}Environment: ${ENVIRONMENT}${NC}"
echo "=================================="

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to generate secrets
generate_secrets() {
    echo -e "${YELLOW}🔐 Generating secrets...${NC}"
    
    # Generate secret key
    SECRET_KEY=$(openssl rand -hex 32)
    DB_PASSWORD=$(openssl rand -base64 32)
    REDIS_PASSWORD=$(openssl rand -base64 32)
    
    # Create .env file
    cat > .env << EOF
SECRET_KEY=${SECRET_KEY}
DB_PASSWORD=${DB_PASSWORD}
REDIS_PASSWORD=${REDIS_PASSWORD}
GRAFANA_PASSWORD=admin
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
EOF
    
    echo -e "${GREEN}✅ Secrets generated and saved to .env${NC}"
}

# Function to setup SSL certificates
setup_ssl() {
    echo -e "${YELLOW}🔒 Setting up SSL certificates...${NC}"
    
    mkdir -p nginx/ssl
    
    if [ ! -f nginx/ssl/cert.pem ] || [ ! -f nginx/ssl/key.pem ]; then
        echo -e "${YELLOW}Generating self-signed certificate for development...${NC}"
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout nginx/ssl/key.pem \
            -out nginx/ssl/cert.pem \
            -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
        echo -e "${GREEN}✅ Self-signed certificate generated${NC}"
    else
        echo -e "${GREEN}✅ SSL certificates already exist${NC}"
    fi
}

# Function to setup monitoring
setup_monitoring() {
    echo -e "${YELLOW}📊 Setting up monitoring...${NC}"
    
    mkdir -p monitoring/grafana/{dashboards,datasources}
    mkdir -p monitoring
    
    # Create Prometheus configuration
    cat > monitoring/prometheus.yml << EOF
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  # - "first_rules.yml"
  # - "second_rules.yml"

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'privacy-platform-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics'
    scrape_interval: 30s

  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:80']
    metrics_path: '/metrics'
    scrape_interval: 30s
EOF

    # Create Grafana datasource
    cat > monitoring/grafana/datasources/prometheus.yml << EOF
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
EOF

    echo -e "${GREEN}✅ Monitoring configuration created${NC}"
}

# Function to deploy with Docker Compose
deploy_docker() {
    echo -e "${YELLOW}🐳 Deploying with Docker Compose...${NC}"
    
    # Check if Docker is running
    if ! command_exists docker; then
        echo -e "${RED}❌ Docker is not installed${NC}"
        exit 1
    fi
    
    if ! docker info >/dev/null 2>&1; then
        echo -e "${RED}❌ Docker is not running${NC}"
        exit 1
    fi
    
    # Check if Docker Compose is available
    if ! command_exists docker-compose && ! docker compose version >/dev/null 2>&1; then
        echo -e "${RED}❌ Docker Compose is not available${NC}"
        exit 1
    fi
    
    # Use docker-compose or docker compose
    DOCKER_COMPOSE_CMD="docker-compose"
    if ! command_exists docker-compose; then
        DOCKER_COMPOSE_CMD="docker compose"
    fi
    
    # Build and start services
    if [ "$ENVIRONMENT" = "production" ]; then
        echo -e "${YELLOW}🏭 Starting production deployment...${NC}"
        $DOCKER_COMPOSE_CMD -f $COMPOSE_FILE -f $PROD_COMPOSE_FILE up -d --build
    else
        echo -e "${YELLOW}🛠️  Starting development deployment...${NC}"
        $DOCKER_COMPOSE_CMD -f $COMPOSE_FILE up -d --build
    fi
    
    echo -e "${GREEN}✅ Services started successfully${NC}"
}

# Function to deploy to Kubernetes
deploy_kubernetes() {
    echo -e "${YELLOW}☸️  Deploying to Kubernetes...${NC}"
    
    if ! command_exists kubectl; then
        echo -e "${RED}❌ kubectl is not installed${NC}"
        exit 1
    fi
    
    # Apply Kubernetes manifests
    echo -e "${YELLOW}Applying Kubernetes manifests...${NC}"
    kubectl apply -f k8s/namespace.yaml
    kubectl apply -f k8s/configmap.yaml
    kubectl apply -f k8s/secrets.yaml
    kubectl apply -f k8s/backend-deployment.yaml
    kubectl apply -f k8s/ingress.yaml
    
    echo -e "${GREEN}✅ Kubernetes deployment completed${NC}"
    
    # Wait for deployment to be ready
    echo -e "${YELLOW}Waiting for deployment to be ready...${NC}"
    kubectl wait --for=condition=available --timeout=300s deployment/privacy-platform-backend -n privacy-platform
    
    echo -e "${GREEN}✅ Deployment is ready${NC}"
}

# Function to run health checks
health_check() {
    echo -e "${YELLOW}🏥 Running health checks...${NC}"
    
    # Wait for services to start
    sleep 30
    
    # Check backend health
    if curl -f http://localhost:8000/api/v1/health/ >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend is healthy${NC}"
    else
        echo -e "${RED}❌ Backend health check failed${NC}"
        return 1
    fi
    
    # Check if Nginx is responding
    if curl -f http://localhost/health >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Nginx is healthy${NC}"
    else
        echo -e "${RED}❌ Nginx health check failed${NC}"
        return 1
    fi
    
    echo -e "${GREEN}✅ All health checks passed${NC}"
}

# Function to show deployment info
show_info() {
    echo -e "${BLUE}📋 Deployment Information${NC}"
    echo "=================================="
    echo -e "${GREEN}API Documentation:${NC} http://localhost:8000/docs"
    echo -e "${GREEN}Health Check:${NC} http://localhost:8000/api/v1/health/"
    echo -e "${GREEN}Grafana Dashboard:${NC} http://localhost:3000 (admin/admin)"
    echo -e "${GREEN}Prometheus:${NC} http://localhost:9090"
    echo ""
    echo -e "${YELLOW}To stop the services:${NC}"
    if [ "$ENVIRONMENT" = "production" ]; then
        echo "  docker-compose -f docker-compose.yml -f docker-compose.prod.yml down"
    else
        echo "  docker-compose down"
    fi
    echo ""
    echo -e "${YELLOW}To view logs:${NC}"
    echo "  docker-compose logs -f backend"
}

# Main deployment flow
main() {
    case "$ENVIRONMENT" in
        "development"|"dev")
            ENVIRONMENT="development"
            ;;
        "production"|"prod")
            ENVIRONMENT="production"
            ;;
        "kubernetes"|"k8s")
            deploy_kubernetes
            exit 0
            ;;
        *)
            echo -e "${RED}❌ Invalid environment: $ENVIRONMENT${NC}"
            echo "Usage: $0 [development|production|kubernetes]"
            exit 1
            ;;
    esac
    
    # Setup steps
    generate_secrets
    setup_ssl
    setup_monitoring
    
    # Deploy
    deploy_docker
    
    # Health checks
    if health_check; then
        show_info
        echo -e "${GREEN}🎉 Deployment completed successfully!${NC}"
    else
        echo -e "${RED}❌ Deployment failed health checks${NC}"
        exit 1
    fi
}

# Run main function
main "$@"