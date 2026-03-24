import { Injectable, OnModuleInit, OnModuleDestroy, NotFoundException, BadRequestException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import Redis from 'ioredis';
import { AddToCartDto, UpdateCartItemDto, CartDto, CartItemDto } from './dto/cart.dto';

@Injectable()
export class CartService implements OnModuleInit, OnModuleDestroy {
  private redis: Redis;
  private readonly CART_TTL = 7 * 24 * 60 * 60; // 7 days in seconds

  constructor(private configService: ConfigService) {}

  onModuleInit() {
    this.redis = new Redis({
      host: this.configService.get('REDIS_HOST', 'localhost'),
      port: parseInt(this.configService.get('REDIS_PORT', '6379')),
      password: this.configService.get('REDIS_PASSWORD', ''),
      db: parseInt(this.configService.get('REDIS_DB', '1')),
      retryStrategy: (times) => Math.min(times * 50, 2000),
      reconnectOnError: () => true,
    });

    this.redis.on('error', (err) => console.error('Redis error:', err));
    this.redis.on('connect', () => console.log('Connected to Redis'));
  }

  onModuleDestroy() {
    this.redis.disconnect();
  }

  private getCartKey(userId: string): string {
    return `cart:${userId}`;
  }

  async getCart(userId: string): Promise<CartDto> {
    const key = this.getCartKey(userId);
    const data = await this.redis.get(key);

    if (!data) {
      return this.emptyCart(userId);
    }

    const cart = JSON.parse(data);
    return this.computeTotals(cart);
  }

  async addItem(userId: string, dto: AddToCartDto): Promise<CartDto> {
    const key = this.getCartKey(userId);
    const data = await this.redis.get(key);
    let cart = data ? JSON.parse(data) : { userId, items: [], updatedAt: new Date().toISOString() };

    const existingIndex = cart.items.findIndex((item: CartItemDto) => item.productId === dto.productId);

    if (existingIndex >= 0) {
      cart.items[existingIndex].quantity += dto.quantity;
      cart.items[existingIndex].price = dto.price; // Update price in case it changed
      cart.items[existingIndex].subtotal = cart.items[existingIndex].quantity * dto.price;
    } else {
      const newItem: CartItemDto = {
        productId: dto.productId,
        sku: dto.sku,
        name: dto.name,
        price: dto.price,
        imageUrl: dto.imageUrl,
        quantity: dto.quantity,
        subtotal: dto.quantity * dto.price,
        addedAt: new Date().toISOString(),
      };
      cart.items.push(newItem);
    }

    cart.updatedAt = new Date().toISOString();
    await this.redis.setex(key, this.CART_TTL, JSON.stringify(cart));
    return this.computeTotals(cart);
  }

  async updateItem(userId: string, productId: string, dto: UpdateCartItemDto): Promise<CartDto> {
    const key = this.getCartKey(userId);
    const data = await this.redis.get(key);

    if (!data) {
      throw new NotFoundException('Cart not found');
    }

    const cart = JSON.parse(data);
    const itemIndex = cart.items.findIndex((item: CartItemDto) => item.productId === productId);

    if (itemIndex === -1) {
      throw new NotFoundException('Item not found in cart');
    }

    if (dto.quantity === 0) {
      cart.items.splice(itemIndex, 1);
    } else {
      cart.items[itemIndex].quantity = dto.quantity;
      cart.items[itemIndex].subtotal = dto.quantity * cart.items[itemIndex].price;
    }

    cart.updatedAt = new Date().toISOString();
    await this.redis.setex(key, this.CART_TTL, JSON.stringify(cart));
    return this.computeTotals(cart);
  }

  async removeItem(userId: string, productId: string): Promise<CartDto> {
    return this.updateItem(userId, productId, { quantity: 0 });
  }

  async clearCart(userId: string): Promise<void> {
    const key = this.getCartKey(userId);
    await this.redis.del(key);
  }

  async mergeGuestCart(userId: string, guestCartId: string): Promise<CartDto> {
    const guestKey = this.getCartKey(`guest:${guestCartId}`);
    const userKey = this.getCartKey(userId);

    const [guestData, userData] = await Promise.all([
      this.redis.get(guestKey),
      this.redis.get(userKey),
    ]);

    if (!guestData) {
      return this.getCart(userId);
    }

    const guestCart = JSON.parse(guestData);
    const userCart = userData ? JSON.parse(userData) : { userId, items: [], updatedAt: new Date().toISOString() };

    // Merge items: if product exists in user cart, take max quantity
    for (const guestItem of guestCart.items) {
      const existingIndex = userCart.items.findIndex((item: CartItemDto) => item.productId === guestItem.productId);
      if (existingIndex >= 0) {
        userCart.items[existingIndex].quantity = Math.max(
          userCart.items[existingIndex].quantity,
          guestItem.quantity
        );
        userCart.items[existingIndex].subtotal = userCart.items[existingIndex].quantity * userCart.items[existingIndex].price;
      } else {
        userCart.items.push(guestItem);
      }
    }

    userCart.updatedAt = new Date().toISOString();
    await Promise.all([
      this.redis.setex(userKey, this.CART_TTL, JSON.stringify(userCart)),
      this.redis.del(guestKey),
    ]);

    return this.computeTotals(userCart);
  }

  private computeTotals(cart: any): CartDto {
    const totalItems = cart.items.reduce((sum: number, item: CartItemDto) => sum + item.quantity, 0);
    const totalPrice = cart.items.reduce((sum: number, item: CartItemDto) => sum + (item.quantity * item.price), 0);

    return {
      ...cart,
      totalItems,
      totalPrice: Math.round(totalPrice * 100) / 100,
    };
  }

  private emptyCart(userId: string): CartDto {
    return {
      userId,
      items: [],
      totalItems: 0,
      totalPrice: 0,
      updatedAt: new Date().toISOString(),
    };
  }
}
