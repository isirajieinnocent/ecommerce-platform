import { Controller, Get } from '@nestjs/common';
import { ApiTags, ApiOperation } from '@nestjs/swagger';
import { DashboardService } from './dashboard.service';

@ApiTags('dashboard')
@Controller('v1/admin/dashboard')
export class DashboardController {
  constructor(private readonly dashboardService: DashboardService) {}

  @Get()
  @ApiOperation({ summary: 'Get dashboard overview metrics' })
  async getDashboard() {
    return this.dashboardService.getDashboardMetrics();
  }

  @Get('health')
  @ApiOperation({ summary: 'Check health of all services' })
  async getServicesHealth() {
    return this.dashboardService.checkServicesHealth();
  }
}
