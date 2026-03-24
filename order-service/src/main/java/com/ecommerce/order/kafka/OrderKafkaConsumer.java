package com.ecommerce.order.kafka;

import com.ecommerce.order.model.Order;
import com.ecommerce.order.service.OrderService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

import java.util.UUID;

@Component
@Slf4j
@RequiredArgsConstructor
public class OrderKafkaConsumer {

    private final OrderService orderService;
    private final ObjectMapper objectMapper;

    @KafkaListener(topics = "payment-events", groupId = "order-service")
    public void handlePaymentEvents(String message) {
        try {
            JsonNode event = objectMapper.readTree(message);
            String eventType = event.get("event").asText();
            log.info("Received payment event: {}", eventType);

            switch (eventType) {
                case "payment.succeeded" -> {
                    String orderId = event.get("orderId").asText();
                    String paymentIntentId = event.get("paymentIntentId").asText();
                    orderService.updateStatus(UUID.fromString(orderId), Order.OrderStatus.CONFIRMED);
                    log.info("Order {} confirmed after successful payment {}", orderId, paymentIntentId);
                }
                case "payment.failed" -> {
                    String orderId = event.get("orderId").asText();
                    orderService.updateStatus(UUID.fromString(orderId), Order.OrderStatus.CANCELLED);
                    log.info("Order {} cancelled after failed payment", orderId);
                }
                default -> log.debug("Unhandled payment event: {}", eventType);
            }
        } catch (Exception e) {
            log.error("Failed to process payment event: {}", e.getMessage(), e);
        }
    }
}
