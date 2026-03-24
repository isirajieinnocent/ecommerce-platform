package com.ecommerce.order.controller;

import com.ecommerce.order.model.Order;
import com.ecommerce.order.service.OrderService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Min;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/v1/orders")
@RequiredArgsConstructor
@Slf4j
public class OrderController {

    private final OrderService orderService;

    @PostMapping
    public ResponseEntity<Order> createOrder(
        @RequestHeader("X-User-ID") String userId,
        @Valid @RequestBody CreateOrderRequest request
    ) {
        List<OrderService.OrderItemInput> items = request.items().stream()
            .map(item -> new OrderService.OrderItemInput(
                item.productId(), item.sku(), item.name(),
                item.imageUrl(), item.quantity(),
                new BigDecimal(item.price().toString())
            ))
            .toList();

        OrderService.ShippingAddress address = new OrderService.ShippingAddress(
            request.shippingAddress().name(),
            request.shippingAddress().street(),
            request.shippingAddress().city(),
            request.shippingAddress().state(),
            request.shippingAddress().country(),
            request.shippingAddress().postalCode()
        );

        Order order = orderService.createOrder(userId, items, address, request.currency());
        return ResponseEntity.status(HttpStatus.CREATED).body(order);
    }

    @GetMapping("/{orderId}")
    public ResponseEntity<Order> getOrder(
        @RequestHeader("X-User-ID") String userId,
        @PathVariable UUID orderId
    ) {
        return orderService.findById(orderId)
            .filter(o -> o.getUserId().equals(userId))
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping
    public ResponseEntity<Page<Order>> getUserOrders(
        @RequestHeader("X-User-ID") String userId,
        @RequestParam(defaultValue = "0") int page,
        @RequestParam(defaultValue = "20") int size
    ) {
        Page<Order> orders = orderService.findByUserId(
            userId,
            PageRequest.of(page, size, Sort.by("createdAt").descending())
        );
        return ResponseEntity.ok(orders);
    }

    @PatchMapping("/{orderId}/status")
    public ResponseEntity<Order> updateStatus(
        @PathVariable UUID orderId,
        @RequestBody UpdateStatusRequest request
    ) {
        try {
            Order.OrderStatus newStatus = Order.OrderStatus.valueOf(request.status().toUpperCase());
            Order order = orderService.updateStatus(orderId, newStatus);
            return ResponseEntity.ok(order);
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().build();
        } catch (IllegalStateException e) {
            return ResponseEntity.status(HttpStatus.CONFLICT).build();
        }
    }

    @PatchMapping("/{orderId}/tracking")
    public ResponseEntity<Order> addTracking(
        @PathVariable UUID orderId,
        @RequestBody TrackingRequest request
    ) {
        Order order = orderService.addTrackingNumber(orderId, request.trackingNumber());
        return ResponseEntity.ok(order);
    }

    @GetMapping("/number/{orderNumber}")
    public ResponseEntity<Order> getByOrderNumber(@PathVariable String orderNumber) {
        return orderService.findByOrderNumber(orderNumber)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    // Request/Response DTOs
    public record CreateOrderRequest(
        @NotEmpty List<OrderItemRequest> items,
        @Valid AddressRequest shippingAddress,
        String currency
    ) {}

    public record OrderItemRequest(
        @NotBlank String productId,
        @NotBlank String sku,
        @NotBlank String name,
        String imageUrl,
        @Min(1) int quantity,
        BigDecimal price
    ) {}

    public record AddressRequest(
        @NotBlank String name,
        @NotBlank String street,
        @NotBlank String city,
        @NotBlank String state,
        @NotBlank String country,
        @NotBlank String postalCode
    ) {}

    public record UpdateStatusRequest(@NotBlank String status) {}
    public record TrackingRequest(@NotBlank String trackingNumber) {}
}
