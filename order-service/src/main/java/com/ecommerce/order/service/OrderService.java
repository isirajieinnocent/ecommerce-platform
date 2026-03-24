package com.ecommerce.order.service;

import com.ecommerce.order.model.Order;
import com.ecommerce.order.model.OrderItem;
import com.ecommerce.order.repository.OrderRepository;
import com.ecommerce.order.statemachine.OrderStateMachine;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

@Service
@Slf4j
@RequiredArgsConstructor
public class OrderService {

    private final OrderRepository orderRepository;
    private final OrderStateMachine stateMachine;
    private final KafkaTemplate<String, String> kafkaTemplate;
    private final ObjectMapper objectMapper;

    @Transactional
    public Order createOrder(String userId, List<OrderItemInput> items, ShippingAddress shippingAddress, String currency) {
        // Compute subtotal
        BigDecimal subtotal = items.stream()
            .map(item -> item.unitPrice().multiply(BigDecimal.valueOf(item.quantity())))
            .reduce(BigDecimal.ZERO, BigDecimal::add);

        BigDecimal tax = subtotal.multiply(new BigDecimal("0.10")); // 10% tax
        BigDecimal shippingCost = subtotal.compareTo(new BigDecimal("50")) > 0 ? BigDecimal.ZERO : new BigDecimal("9.99");
        BigDecimal totalAmount = subtotal.add(tax).add(shippingCost);

        Order order = Order.builder()
            .orderNumber(generateOrderNumber())
            .userId(userId)
            .subtotal(subtotal)
            .shippingCost(shippingCost)
            .tax(tax)
            .totalAmount(totalAmount)
            .currency(currency != null ? currency : "USD")
            .shippingName(shippingAddress.name())
            .shippingStreet(shippingAddress.street())
            .shippingCity(shippingAddress.city())
            .shippingState(shippingAddress.state())
            .shippingCountry(shippingAddress.country())
            .shippingPostalCode(shippingAddress.postalCode())
            .build();

        List<OrderItem> orderItems = items.stream()
            .map(item -> OrderItem.builder()
                .order(order)
                .productId(item.productId())
                .sku(item.sku())
                .name(item.name())
                .imageUrl(item.imageUrl())
                .quantity(item.quantity())
                .unitPrice(item.unitPrice())
                .subtotal(item.unitPrice().multiply(BigDecimal.valueOf(item.quantity())))
                .build())
            .toList();

        order.setItems(orderItems);
        Order saved = orderRepository.save(order);
        publishOrderEvent("order.created", saved);
        return saved;
    }

    @Transactional
    public Order updateStatus(UUID orderId, Order.OrderStatus newStatus) {
        Order order = orderRepository.findById(orderId)
            .orElseThrow(() -> new RuntimeException("Order not found: " + orderId));

        Order transitioned = stateMachine.transition(order, newStatus);
        Order saved = orderRepository.save(transitioned);
        publishOrderEvent("order." + newStatus.name().toLowerCase(), saved);
        return saved;
    }

    @Transactional
    public Order addTrackingNumber(UUID orderId, String trackingNumber) {
        Order order = orderRepository.findById(orderId)
            .orElseThrow(() -> new RuntimeException("Order not found: " + orderId));
        order.setTrackingNumber(trackingNumber);
        return orderRepository.save(order);
    }

    @Transactional(readOnly = true)
    public Optional<Order> findById(UUID orderId) {
        return orderRepository.findById(orderId);
    }

    @Transactional(readOnly = true)
    public Page<Order> findByUserId(String userId, Pageable pageable) {
        return orderRepository.findByUserId(userId, pageable);
    }

    @Transactional(readOnly = true)
    public Optional<Order> findByOrderNumber(String orderNumber) {
        return orderRepository.findByOrderNumber(orderNumber);
    }

    private String generateOrderNumber() {
        String timestamp = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd"));
        String random = String.format("%06d", new Random().nextInt(999999));
        return "ORD-" + timestamp + "-" + random;
    }

    private void publishOrderEvent(String eventType, Order order) {
        try {
            Map<String, Object> event = new HashMap<>();
            event.put("event", eventType);
            event.put("orderId", order.getId().toString());
            event.put("orderNumber", order.getOrderNumber());
            event.put("userId", order.getUserId());
            event.put("status", order.getStatus().name());
            event.put("totalAmount", order.getTotalAmount());
            event.put("currency", order.getCurrency());

            List<Map<String, Object>> itemsList = order.getItems().stream()
                .map(item -> {
                    Map<String, Object> itemMap = new HashMap<>();
                    itemMap.put("productId", item.getProductId());
                    itemMap.put("sku", item.getSku());
                    itemMap.put("quantity", item.getQuantity());
                    return itemMap;
                })
                .toList();
            event.put("items", itemsList);

            String message = objectMapper.writeValueAsString(event);
            kafkaTemplate.send("order-events", order.getId().toString(), message);
        } catch (Exception e) {
            log.error("Failed to publish order event: {}", e.getMessage());
        }
    }

    public record OrderItemInput(
        String productId, String sku, String name,
        String imageUrl, int quantity, BigDecimal unitPrice
    ) {}

    public record ShippingAddress(
        String name, String street, String city,
        String state, String country, String postalCode
    ) {}
}
