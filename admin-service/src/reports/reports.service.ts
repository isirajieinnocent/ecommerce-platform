import { Injectable } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { ConfigService } from '@nestjs/config';
import { firstValueFrom } from 'rxjs';

export interface SalesReport {
  period: string;
  startDate: string;
  endDate: string;
  totalOrders: number;
  totalRevenue: number;
  averageOrderValue: number;
  topProducts: Array<{ productId: string; name: string; quantity: number; revenue: number }>;
  revenueByDay: Array<{ date: string; revenue: number; orders: number }>;
}

export interface InventoryReport {
  lowStockItems: Array<{ productId: string; sku: string; quantityOnHand: number; reorderPoint: number }>;
  outOfStockItems: Array<{ productId: string; sku: string }>;
  totalSkus: number;
  totalValue: number;
}

@Injectable()
export class ReportsService {
  private readonly orderServiceUrl: string;
  private readonly inventoryServiceUrl: string;
  private readonly productServiceUrl: string;

  constructor(
    private readonly httpService: HttpService,
    private readonly config: ConfigService,
  ) {
    this.orderServiceUrl = config.get('ORDER_SERVICE_URL', 'http://order-service:8005');
    this.inventoryServiceUrl = config.get('INVENTORY_SERVICE_URL', 'http://inventory-service:8004');
    this.productServiceUrl = config.get('PRODUCT_SERVICE_URL', 'http://product-service:8003');
  }

  async getSalesReport(period: string = 'monthly'): Promise<SalesReport> {
    const now = new Date();
    let startDate: Date;

    switch (period) {
      case 'daily':
        startDate = new Date(now.getTime() - 24 * 60 * 60 * 1000);
        break;
      case 'weekly':
        startDate = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
        break;
      case 'monthly':
      default:
        startDate = new Date(now.getFullYear(), now.getMonth(), 1);
        break;
    }

    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.orderServiceUrl}/v1/orders/reports/sales`, {
          params: { startDate: startDate.toISOString(), endDate: now.toISOString() },
        })
      );
      return response.data;
    } catch {
      // Return mock data if service is unavailable
      return {
        period,
        startDate: startDate.toISOString(),
        endDate: now.toISOString(),
        totalOrders: 0,
        totalRevenue: 0,
        averageOrderValue: 0,
        topProducts: [],
        revenueByDay: [],
      };
    }
  }

  async getInventoryReport(): Promise<InventoryReport> {
    try {
      const [lowStock, allInventory] = await Promise.allSettled([
        firstValueFrom(this.httpService.get(`${this.inventoryServiceUrl}/v1/inventory/low-stock`)),
        firstValueFrom(this.httpService.get(`${this.inventoryServiceUrl}/v1/inventory`)),
      ]);

      const lowStockItems = lowStock.status === 'fulfilled' ? lowStock.value.data || [] : [];
      const allItems = allInventory.status === 'fulfilled' ? allInventory.value.data?.content || [] : [];

      return {
        lowStockItems: lowStockItems.filter((i: any) => i.status === 'LOW_STOCK'),
        outOfStockItems: allItems.filter((i: any) => i.status === 'OUT_OF_STOCK'),
        totalSkus: allItems.length,
        totalValue: 0,
      };
    } catch {
      return {
        lowStockItems: [],
        outOfStockItems: [],
        totalSkus: 0,
        totalValue: 0,
      };
    }
  }

  async getUserReport(): Promise<Record<string, any>> {
    try {
      const response = await firstValueFrom(
        this.httpService.get(`${this.orderServiceUrl}/v1/users/reports`)
      );
      return response.data;
    } catch {
      return { totalUsers: 0, newUsersThisMonth: 0, activeUsers: 0 };
    }
  }
}
