import { Controller, Get, Query } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiQuery } from '@nestjs/swagger';
import { ReportsService } from './reports.service';

@ApiTags('reports')
@Controller('v1/admin/reports')
export class ReportsController {
  constructor(private readonly reportsService: ReportsService) {}

  @Get('sales')
  @ApiOperation({ summary: 'Get sales report' })
  @ApiQuery({ name: 'period', enum: ['daily', 'weekly', 'monthly'], required: false })
  async getSalesReport(@Query('period') period: string = 'monthly') {
    return this.reportsService.getSalesReport(period);
  }

  @Get('inventory')
  @ApiOperation({ summary: 'Get inventory report' })
  async getInventoryReport() {
    return this.reportsService.getInventoryReport();
  }

  @Get('users')
  @ApiOperation({ summary: 'Get user report' })
  async getUserReport() {
    return this.reportsService.getUserReport();
  }
}
