package com.ecommerce.inventory.service;

import com.ecommerce.inventory.model.Inventory;
import com.ecommerce.inventory.repository.InventoryRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@Service
@Slf4j
@RequiredArgsConstructor
public class InventoryService {

    private final InventoryRepository inventoryRepository;
    private final KafkaTemplate<String, String> kafkaTemplate;
    private final ObjectMapper objectMapper;

    @Transactional(readOnly = true)
    public Optional<Inventory> findByProductId(String productId) {
        return inventoryRepository.findByProductId(productId);
    }

    @Transactional(readOnly = true)
    public Optional<Inventory> findBySku(String sku) {
        return inventoryRepository.findBySku(sku);
    }

    @Transactional(readOnly = true)
    public List<Inventory> getLowStockItems() {
        return inventoryRepository.findLowStockItems();
    }

    @Transactional
    public Inventory createInventory(String productId, String sku, int quantity, String warehouseLocation) {
        Inventory inventory = Inventory.builder()
            .productId(productId)
            .sku(sku)
            .quantityOnHand(quantity)
            .warehouseLocation(warehouseLocation != null ? warehouseLocation : "DEFAULT")
            .status(quantity > 0 ? Inventory.InventoryStatus.IN_STOCK : Inventory.InventoryStatus.OUT_OF_STOCK)
            .build();

        Inventory saved = inventoryRepository.save(inventory);
        publishInventoryEvent("inventory.created", saved);
        return saved;
    }

    @Transactional
    public Inventory updateQuantity(String productId, int delta) {
        Inventory inventory = inventoryRepository.findByProductId(productId)
            .orElseThrow(() -> new RuntimeException("Inventory not found for product: " + productId));

        int newQuantity = inventory.getQuantityOnHand() + delta;
        if (newQuantity < 0) {
            throw new IllegalStateException("Insufficient stock. Available: " + inventory.getAvailableQuantity());
        }

        inventory.setQuantityOnHand(newQuantity);
        inventory.setStatus(determineStatus(newQuantity, inventory.getQuantityReserved(), inventory.getReorderPoint()));

        Inventory saved = inventoryRepository.save(inventory);
        publishInventoryEvent("inventory.updated", saved);
        return saved;
    }

    @Transactional
    public boolean reserveStock(String productId, int quantity) {
        int updated = inventoryRepository.reserveStock(productId, quantity);
        if (updated == 0) {
            log.warn("Failed to reserve {} units of product {}", quantity, productId);
            return false;
        }

        inventoryRepository.findByProductId(productId).ifPresent(inv -> {
            inv.setStatus(determineStatus(inv.getQuantityOnHand(), inv.getQuantityReserved() + quantity, inv.getReorderPoint()));
            inventoryRepository.save(inv);
            publishInventoryEvent("inventory.reserved", inv);
        });

        return true;
    }

    @Transactional
    public boolean confirmReservation(String productId, int quantity) {
        int updated = inventoryRepository.confirmReservation(productId, quantity);
        if (updated == 0) {
            log.warn("Failed to confirm reservation for {} units of product {}", quantity, productId);
            return false;
        }

        inventoryRepository.findByProductId(productId).ifPresent(inv ->
            publishInventoryEvent("inventory.confirmed", inv)
        );
        return true;
    }

    @Transactional
    public boolean releaseReservation(String productId, int quantity) {
        int updated = inventoryRepository.releaseReservation(productId, quantity);
        if (updated == 0) {
            log.warn("Failed to release reservation for {} units of product {}", quantity, productId);
            return false;
        }
        return true;
    }

    private Inventory.InventoryStatus determineStatus(int onHand, int reserved, int reorderPoint) {
        int available = onHand - reserved;
        if (available <= 0) return Inventory.InventoryStatus.OUT_OF_STOCK;
        if (available <= reorderPoint) return Inventory.InventoryStatus.LOW_STOCK;
        return Inventory.InventoryStatus.IN_STOCK;
    }

    private void publishInventoryEvent(String eventType, Inventory inventory) {
        try {
            Map<String, Object> event = new HashMap<>();
            event.put("event", eventType);
            event.put("productId", inventory.getProductId());
            event.put("sku", inventory.getSku());
            event.put("quantityOnHand", inventory.getQuantityOnHand());
            event.put("quantityAvailable", inventory.getAvailableQuantity());
            event.put("status", inventory.getStatus().name());

            String message = objectMapper.writeValueAsString(event);
            kafkaTemplate.send("inventory-events", inventory.getProductId(), message);
        } catch (Exception e) {
            log.error("Failed to publish inventory event: {}", e.getMessage());
        }
    }
}
