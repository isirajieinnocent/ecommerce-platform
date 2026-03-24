package com.ecommerce.inventory.controller;

import com.ecommerce.inventory.model.Inventory;
import com.ecommerce.inventory.service.InventoryService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/v1/inventory")
@RequiredArgsConstructor
@Slf4j
public class InventoryController {

    private final InventoryService inventoryService;

    @GetMapping("/product/{productId}")
    public ResponseEntity<Inventory> getByProductId(@PathVariable String productId) {
        return inventoryService.findByProductId(productId)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/sku/{sku}")
    public ResponseEntity<Inventory> getBySku(@PathVariable String sku) {
        return inventoryService.findBySku(sku)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/low-stock")
    public ResponseEntity<List<Inventory>> getLowStockItems() {
        return ResponseEntity.ok(inventoryService.getLowStockItems());
    }

    @PostMapping
    public ResponseEntity<Inventory> createInventory(@Valid @RequestBody CreateInventoryRequest request) {
        Inventory inventory = inventoryService.createInventory(
            request.productId(),
            request.sku(),
            request.quantity(),
            request.warehouseLocation()
        );
        return ResponseEntity.status(HttpStatus.CREATED).body(inventory);
    }

    @PatchMapping("/product/{productId}/adjust")
    public ResponseEntity<Inventory> adjustQuantity(
        @PathVariable String productId,
        @RequestBody AdjustQuantityRequest request
    ) {
        try {
            Inventory inventory = inventoryService.updateQuantity(productId, request.delta());
            return ResponseEntity.ok(inventory);
        } catch (RuntimeException e) {
            return ResponseEntity.badRequest().build();
        }
    }

    @PostMapping("/product/{productId}/reserve")
    public ResponseEntity<Map<String, Object>> reserveStock(
        @PathVariable String productId,
        @RequestBody ReserveStockRequest request
    ) {
        boolean success = inventoryService.reserveStock(productId, request.quantity());
        if (success) {
            return ResponseEntity.ok(Map.of("success", true, "message", "Stock reserved successfully"));
        }
        return ResponseEntity.status(HttpStatus.CONFLICT)
            .body(Map.of("success", false, "message", "Insufficient stock available"));
    }

    @PostMapping("/product/{productId}/confirm-reservation")
    public ResponseEntity<Map<String, Object>> confirmReservation(
        @PathVariable String productId,
        @RequestBody ReserveStockRequest request
    ) {
        boolean success = inventoryService.confirmReservation(productId, request.quantity());
        return ResponseEntity.ok(Map.of("success", success));
    }

    @PostMapping("/product/{productId}/release-reservation")
    public ResponseEntity<Map<String, Object>> releaseReservation(
        @PathVariable String productId,
        @RequestBody ReserveStockRequest request
    ) {
        boolean success = inventoryService.releaseReservation(productId, request.quantity());
        return ResponseEntity.ok(Map.of("success", success));
    }

    public record CreateInventoryRequest(
        @NotBlank String productId,
        @NotBlank String sku,
        @Min(0) int quantity,
        String warehouseLocation
    ) {}

    public record AdjustQuantityRequest(int delta) {}

    public record ReserveStockRequest(@Min(1) int quantity) {}
}
