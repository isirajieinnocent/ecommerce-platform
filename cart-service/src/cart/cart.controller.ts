import {
  Controller, Get, Post, Put, Delete, Patch, Body, Param, Headers, HttpCode, HttpStatus
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiHeader } from '@nestjs/swagger';
import { CartService } from './cart.service';
import { AddToCartDto, UpdateCartItemDto, CartDto } from './dto/cart.dto';

@ApiTags('cart')
@Controller('v1/cart')
@ApiHeader({ name: 'X-User-ID', required: true, description: 'Authenticated user ID' })
export class CartController {
  constructor(private readonly cartService: CartService) {}

  @Get()
  @ApiOperation({ summary: 'Get current user cart' })
  async getCart(@Headers('x-user-id') userId: string): Promise<CartDto> {
    return this.cartService.getCart(userId);
  }

  @Post('/items')
  @ApiOperation({ summary: 'Add item to cart' })
  async addItem(
    @Headers('x-user-id') userId: string,
    @Body() dto: AddToCartDto,
  ): Promise<CartDto> {
    return this.cartService.addItem(userId, dto);
  }

  @Patch('/items/:productId')
  @ApiOperation({ summary: 'Update item quantity in cart' })
  async updateItem(
    @Headers('x-user-id') userId: string,
    @Param('productId') productId: string,
    @Body() dto: UpdateCartItemDto,
  ): Promise<CartDto> {
    return this.cartService.updateItem(userId, productId, dto);
  }

  @Delete('/items/:productId')
  @ApiOperation({ summary: 'Remove item from cart' })
  async removeItem(
    @Headers('x-user-id') userId: string,
    @Param('productId') productId: string,
  ): Promise<CartDto> {
    return this.cartService.removeItem(userId, productId);
  }

  @Delete()
  @HttpCode(HttpStatus.NO_CONTENT)
  @ApiOperation({ summary: 'Clear entire cart' })
  async clearCart(@Headers('x-user-id') userId: string): Promise<void> {
    return this.cartService.clearCart(userId);
  }

  @Post('/merge/:guestCartId')
  @ApiOperation({ summary: 'Merge guest cart into user cart after login' })
  async mergeCart(
    @Headers('x-user-id') userId: string,
    @Param('guestCartId') guestCartId: string,
  ): Promise<CartDto> {
    return this.cartService.mergeGuestCart(userId, guestCartId);
  }

  @Get('/health')
  health() {
    return { status: 'healthy', service: 'cart-service' };
  }
}
