import { Injectable, OnModuleInit, OnModuleDestroy } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { ConfigService } from '@nestjs/config';
import { firstValueFrom } from 'rxjs';
import Redis from 'ioredis';

interface DashboardMetrics {
  orders: {
    total: number;
    today: number;
    pending: number;
    revenue: number;
    revenueToday: number;
  };
  users: {
    total: number;
    newToday: number;
    active: number;
  };
  products: {
    total: number;
    active: number;
    lowStock: number;
  };
  systemHealth: {
    services: Record<string, string>;
    timestamp: string;
  };
}

@Injectable()
export class DashboardService implements OnModuleInit, OnModuleDestroy {
  private redis: Redis;
  private readonly CACHE_TTL = 60; // 1 minute

  private readonly serviceUrls: Record<string, string>;

  constructor(
    private readonly httpService: HttpService,
    private readonly config: ConfigService,
  ) {
    this.serviceUrls = {
      order: config.get('ORDER_SERVICE_URL', 'http://order-service:8005'),
      user: config.get('USER_SERVICE_URL', 'http://user-service:8002'),
      product: config.get('PRODUCT_SERVICE_URL', 'http://product-service:8003'),
      inventory: config.get('INVENTORY_SERVICE_URL', 'http://inventory-service:8004'),
      payment: config.get('PAYMENT_SERVICE_URL', 'http://payment-service:8006'),
    };
  }

  onModuleInit() {
    this.redis = new Redis({
      host: this.config.get('REDIS_HOST', 'localhost'),
      port: parseInt(this.config.get('REDIS_PORT', '6379')),
      password: this.config.get('REDIS_PASSWORD', ''),
      db: parseInt(this.config.get('REDIS_DB', '5')),
    });
  }

  onModuleDestroy() {
    this.redis.disconnect();
  }

  async getDashboardMetrics(): Promise<DashboardMetrics> {
    const cacheKey = 'admin:dashboard:metrics';
    const cached = await this.redis.get(cacheKey);
    if (cached) {
      return JSON.parse(cached);
    }

    const [orders, users, products, inventory, health] = await Promise.allSettled([
      this.fetchOrderMetrics(),
      this.fetchUserMetrics(),
      this.fetchProductMetrics(),
      this.fetchInventoryMetrics(),
      this.checkServicesHealth(),
    ]);

    const metrics: DashboardMetrics = {
      orders: orders.status === 'fulfilled' ? orders.value : { total: 0, today: 0, pending: 0, revenue: 0, revenueToday: 0 },
      users: users.status === 'fulfilled' ? users.value : { total: 0, newToday: 0, active: 0 },
      products: products.status === 'fulfilled' ? products.value : { total: 0, active: 0, lowStock: 0 },
      systemHealth: health.status === 'fulfilled' ? health.value : { services: {}, timestamp: new Date().toISOString() },
    };

    await this.redis.setex(cacheKey, this.CACHE_TTL, JSON.stringify(metrics));
    return metrics;
  }

  private async fetchOrderMetrics() {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.serviceUrls.order}/v1/orders/metrics`)
      );
      return response.data;
    } catch {
      return { total: 0, today: 0, pending: 0, revenue: 0, revenueToday: 0 };
    }
  }

  private async fetchUserMetrics() {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.serviceUrls.user}/v1/users/metrics`)
      );
      return response.data;
    } catch {
      return { total: 0, newToday: 0, active: 0 };
    }
  }

  private async fetchProductMetrics() {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.serviceUrls.product}/v1/products/metrics`)
      );
      return response.data;
    } catch {
      return { total: 0, active: 0, lowStock: 0 };
    }
  }

  private async fetchInventoryMetrics() {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.serviceUrls.inventory}/v1/inventory/low-stock`)
      );
      return { lowStockItems: response.data?.length || 0 };
    } catch {
      return { lowStockItems: 0 };
    }
  }

  async checkServicesHealth(): Promise<{ services: Record<string, string>; timestamp: string }> {
    const serviceChecks = Object.entries(this.serviceUrls).map(async ([name, url]) => {
      try {
        await firstValueFrom(this.httpService.get(`${url}/health`, { timeout: 3000 }));
        return [name, 'healthy'];
      } catch {
        return [name, 'unhealthy'];
      }
    });

    const results = await Promise.all(serviceChecks);
    return {
      services: Object.fromEntries(results),
      timestamp: new Date().toISOString(),
    };
  }
}
