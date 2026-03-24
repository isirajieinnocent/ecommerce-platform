package com.ecommerce.inventory.kafka;

import com.ecommerce.inventory.service.InventoryService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

@Component
@Slf4j
@RequiredArgsConstructor
public class InventoryKafkaConsumer {

    private final InventoryService inventoryService;
    private final ObjectMapper objectMapper;

    @KafkaListener(topics = "order-events", groupId = "inventory-service")
    public void handleOrderEvents(String message) {
        try {
            JsonNode event = objectMapper.readTree(message);
            String eventType = event.get("event").asText();
            log.info("Received order event: {}", eventType);

            switch (eventType) {
                case "order.confirmed" -> handleOrderConfirmed(event);
                case "order.cancelled" -> handleOrderCancelled(event);
                case "order.shipped" -> handleOrderShipped(event);
                default -> log.debug("Unhandled order event: {}", eventType);
            }
        } catch (Exception e) {
            log.error("Failed to process order event: {}", e.getMessage(), e);
        }
    }

    @KafkaListener(topics = "product-events", groupId = "inventory-service")
    public void handleProductEvents(String message) {
        try {
            JsonNode event = objectMapper.readTree(message);
            String eventType = event.get("event").asText();

            if ("product.created".equals(eventType)) {
                JsonNode data = event.get("data");
                String productId = data.get("id").asText();
                String sku = data.get("sku").asText();

                // Auto-create inventory record for new products
                if (inventoryService.findByProductId(productId).isEmpty()) {
                    inventoryService.createInventory(productId, sku, 0, "DEFAULT");
                    log.info("Auto-created inventory for new product: {}", productId);
                }
            }
        } catch (Exception e) {
            log.error("Failed to process product event: {}", e.getMessage(), e);
        }
    }

    private void handleOrderConfirmed(JsonNode event) {
        JsonNode items = event.get("items");
        if (items != null && items.isArray()) {
            items.forEach(item -> {
                String productId = item.get("productId").asText();
                int qty = item.get("quantity").asInt();
                inventoryService.reserveStock(productId, qty);
            });
        }
    }

    private void handleOrderCancelled(JsonNode event) {
        JsonNode items = event.get("items");
        if (items != null && items.isArray()) {
            items.forEach(item -> {
                String productId = item.get("productId").asText();
                int qty = item.get("quantity").asInt();
                inventoryService.releaseReservation(productId, qty);
            });
        }
    }

    private void handleOrderShipped(JsonNode event) {
        JsonNode items = event.get("items");
        if (items != null && items.isArray()) {
            items.forEach(item -> {
                String productId = item.get("productId").asText();
                int qty = item.get("quantity").asInt();
                inventoryService.confirmReservation(productId, qty);
            });
        }
    }
}
