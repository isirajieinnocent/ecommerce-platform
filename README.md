# Ecommerce Platform — Microservices Architecture

A production-grade ecommerce platform built with 13 microservices, deployable on Kubernetes.

## Architecture Overview

```
                          ┌──────────────────────────────────────────────────────┐
                          │                  Kubernetes Cluster                   │
                          │  ┌──────────────────────────────────────────────────┐│
  Internet ───► Ingress ──┼──► api-gateway :3000                                ││
                          │  └──────┬─────────────────────────────────────────  ││
                          │         │ JWT auth + rate limiting + proxy            ││
                          │    ┌────┴──────────────────────────────────────┐    ││
                          │    │                  Services                  │    ││
                          │    │  auth       :8001  user         :8002     │    ││
                          │    │  product    :8003  inventory    :8004     │    ││
                          │    │  cart       :3001  order        :8005     │    ││
                          │    │  payment    :8006  notification :8007     │    ││
                          │    │  search     :8008  review       :8009     │    ││
                          │    │  recommendation :8010  admin    :3002     │    ││
                          │    └────────────────────────────────────────────┘    ││
                          │  Infrastructure:  Kafka | Redis | PostgreSQL | ES    ││
                          └──────────────────────────────────────────────────────┘│
                          └────────────────────────────────────────────────────────┘
```

## Services

| # | Service | Language/Framework | Port | Description |
|---|---------|-------------------|------|-------------|
| 1 | api-gateway | Node.js/Express | 3000 | Single entry point, JWT auth, rate limiting, proxying |
| 2 | auth-service | Go/Gin | 8001 | JWT issue/refresh, password reset, user registration |
| 3 | user-service | Go/Gin | 8002 | User profiles, addresses |
| 4 | product-service | Python/FastAPI | 8003 | Product catalog, categories, Kafka events |
| 5 | inventory-service | Java/Spring Boot | 8004 | Stock management, reservations, Kafka consumer |
| 6 | cart-service | Node.js/NestJS | 3001 | Redis-backed shopping cart |
| 7 | order-service | Java/Spring Boot | 8005 | Order management, state machine, Kafka |
| 8 | payment-service | Go/Gin | 8006 | Stripe integration, idempotent payments |
| 9 | notification-service | Python/FastAPI+Celery | 8007 | Email (SendGrid) + SMS (Twilio) |
| 10 | search-service | Python/FastAPI | 8008 | Elasticsearch full-text search |
| 11 | review-service | Python/FastAPI | 8009 | Product reviews and ratings |
| 12 | recommendation-service | Python/FastAPI | 8010 | Collaborative filtering recommendations |
| 13 | admin-service | Node.js/NestJS | 3002 | Dashboard, reports, service aggregation |

## Prerequisites

- Docker & Docker Compose (for local development)
- kubectl + a Kubernetes cluster (for production)
- Helm (optional, for infrastructure charts)

## Local Development

### 1. Start all services with Docker Compose

```bash
# Copy and configure env
cp .env.example .env
# Edit .env with your Stripe, SendGrid, Twilio keys

# Start everything
docker-compose up --build

# Or start just infrastructure first
docker-compose up postgres redis kafka elasticsearch -d
# Then start services
docker-compose up
```

### 2. Available endpoints (local)

| Service | URL |
|---------|-----|
| API Gateway | http://localhost:3000 |
| Auth Service | http://localhost:8001 |
| User Service | http://localhost:8002 |
| Product Service | http://localhost:8003/docs |
| Inventory Service | http://localhost:8004/actuator |
| Cart Service | http://localhost:3001/docs |
| Order Service | http://localhost:8005/actuator |
| Payment Service | http://localhost:8006 |
| Notification Service | http://localhost:8007/docs |
| Search Service | http://localhost:8008/docs |
| Review Service | http://localhost:8009/docs |
| Recommendation Service | http://localhost:8010/docs |
| Admin Service | http://localhost:3002/docs |

### 3. Example API flows

**Register and login:**
```bash
# Register
curl -X POST http://localhost:3000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"Password123!","first_name":"John","last_name":"Doe"}'

# Login
curl -X POST http://localhost:3000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"Password123!"}'
```

**Browse products:**
```bash
curl http://localhost:3000/api/products?page=1&limit=20
curl http://localhost:3000/api/search?q=laptop&min_price=500
```

**Add to cart:**
```bash
curl -X POST http://localhost:3000/api/cart/items \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"productId":"abc123","sku":"LAP-001","name":"Laptop Pro","price":999.99,"quantity":1}'
```

**Place order:**
```bash
curl -X POST http://localhost:3000/api/orders \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [{"productId":"abc123","sku":"LAP-001","name":"Laptop Pro","quantity":1,"price":999.99}],
    "shippingAddress": {"name":"John Doe","street":"123 Main St","city":"New York","state":"NY","country":"US","postalCode":"10001"},
    "currency": "USD"
  }'
```

## Kubernetes Deployment

### 1. Create namespaces
```bash
kubectl apply -f infrastructure/kubernetes/namespaces/namespaces.yaml
```

### 2. Deploy infrastructure
```bash
# Redis
kubectl apply -f infrastructure/redis/service.yaml
kubectl apply -f infrastructure/redis/statefulset.yaml

# Kafka
kubectl apply -f infrastructure/kafka/service.yaml
kubectl apply -f infrastructure/kafka/statefulset.yaml

# Wait for infrastructure to be ready
kubectl wait --for=condition=ready pod -l app=redis -n ecommerce --timeout=120s
kubectl wait --for=condition=ready pod -l app=kafka -n ecommerce --timeout=180s
```

### 3. Create secrets
```bash
# Auth secrets
kubectl create secret generic auth-service-secrets \
  --from-literal=JWT_SECRET=your-very-long-secret \
  --from-literal=DB_PASSWORD=your-db-password \
  -n ecommerce

# Payment secrets
kubectl create secret generic payment-service-secrets \
  --from-literal=STRIPE_SECRET_KEY=sk_live_xxx \
  --from-literal=DB_PASSWORD=your-db-password \
  -n ecommerce

# Notification secrets
kubectl create secret generic notification-service-secrets \
  --from-literal=SENDGRID_API_KEY=SG.xxx \
  --from-literal=TWILIO_ACCOUNT_SID=ACxxx \
  --from-literal=TWILIO_AUTH_TOKEN=xxx \
  -n ecommerce
```

### 4. Deploy services
```bash
# Deploy all services
for service in api-gateway auth-service user-service product-service \
  inventory-service cart-service order-service payment-service \
  notification-service search-service review-service \
  recommendation-service admin-service; do
  kubectl apply -f $service/k8s/ -n ecommerce
done

# Apply Ingress
kubectl apply -f infrastructure/kubernetes/ingress/ingress.yaml
```

### 5. Build and push images
```bash
# Build all images
for service in api-gateway auth-service user-service product-service \
  inventory-service cart-service order-service payment-service \
  notification-service search-service review-service \
  recommendation-service admin-service; do
  docker build -t ecommerce/$service:latest ./$service/
  docker push ecommerce/$service:latest
done
```

## Kafka Topics

| Topic | Producers | Consumers |
|-------|-----------|-----------|
| `product-events` | product-service | inventory-service, search-service |
| `order-events` | order-service | inventory-service, notification-service, recommendation-service |
| `payment-events` | payment-service | order-service, notification-service |
| `inventory-events` | inventory-service | notification-service |
| `user-events` | auth-service | notification-service |

## Order State Machine

```
PENDING ──► CONFIRMED ──► PROCESSING ──► SHIPPED ──► DELIVERED ──► REFUNDED
   │              │
   └──────────────┴──► CANCELLED
```

## Environment Variables

See `k8s/configmap.yaml` in each service directory for all configuration.
Sensitive values (passwords, API keys) should be stored in Kubernetes Secrets.

## Monitoring

The platform is configured with:
- Spring Boot Actuator endpoints (`/actuator/health`, `/actuator/metrics`, `/actuator/prometheus`)
- Prometheus scrape annotations on all services
- Health/readiness probes on all Kubernetes deployments

## Project Structure

```
ecommerce-platform/
├── api-gateway/          # Node.js/Express - entry point
├── auth-service/         # Go/Gin - authentication
├── user-service/         # Go/Gin - user profiles
├── product-service/      # Python/FastAPI - product catalog
├── inventory-service/    # Java/Spring Boot - stock management
├── cart-service/         # Node.js/NestJS - shopping cart
├── order-service/        # Java/Spring Boot - order processing
├── payment-service/      # Go/Gin - payment processing
├── notification-service/ # Python/FastAPI+Celery - notifications
├── search-service/       # Python/FastAPI+ES - full-text search
├── review-service/       # Python/FastAPI - product reviews
├── recommendation-service/ # Python/FastAPI - recommendations
├── admin-service/        # Node.js/NestJS - admin dashboard
├── infrastructure/
│   ├── kafka/
│   ├── redis/
│   └── kubernetes/
│       ├── namespaces/
│       └── ingress/
└── docker-compose.yml
```
