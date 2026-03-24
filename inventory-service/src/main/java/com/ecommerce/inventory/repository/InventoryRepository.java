package com.ecommerce.inventory.repository;

import com.ecommerce.inventory.model.Inventory;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface InventoryRepository extends JpaRepository<Inventory, UUID> {

    Optional<Inventory> findByProductId(String productId);

    Optional<Inventory> findBySku(String sku);

    List<Inventory> findByStatus(Inventory.InventoryStatus status);

    @Query("SELECT i FROM Inventory i WHERE i.quantityOnHand - i.quantityReserved <= i.reorderPoint")
    List<Inventory> findLowStockItems();

    @Modifying
    @Query("UPDATE Inventory i SET i.quantityReserved = i.quantityReserved + :qty WHERE i.productId = :productId AND (i.quantityOnHand - i.quantityReserved) >= :qty")
    int reserveStock(@Param("productId") String productId, @Param("qty") int qty);

    @Modifying
    @Query("UPDATE Inventory i SET i.quantityReserved = i.quantityReserved - :qty, i.quantityOnHand = i.quantityOnHand - :qty WHERE i.productId = :productId AND i.quantityReserved >= :qty")
    int confirmReservation(@Param("productId") String productId, @Param("qty") int qty);

    @Modifying
    @Query("UPDATE Inventory i SET i.quantityReserved = i.quantityReserved - :qty WHERE i.productId = :productId AND i.quantityReserved >= :qty")
    int releaseReservation(@Param("productId") String productId, @Param("qty") int qty);
}
