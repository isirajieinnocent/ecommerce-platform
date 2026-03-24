package com.ecommerce.order.statemachine;

import com.ecommerce.order.model.Order;
import com.ecommerce.order.model.Order.OrderStatus;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.EnumSet;
import java.util.Map;
import java.util.Set;

/**
 * Order State Machine: PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED
 * Can also transition to CANCELLED from PENDING or CONFIRMED
 * Can also transition to REFUNDED from DELIVERED
 */
@Component
@Slf4j
public class OrderStateMachine {

    private static final Map<OrderStatus, Set<OrderStatus>> VALID_TRANSITIONS = new EnumMap<>(OrderStatus.class);

    static {
        VALID_TRANSITIONS.put(OrderStatus.PENDING, EnumSet.of(OrderStatus.CONFIRMED, OrderStatus.CANCELLED));
        VALID_TRANSITIONS.put(OrderStatus.CONFIRMED, EnumSet.of(OrderStatus.PROCESSING, OrderStatus.CANCELLED));
        VALID_TRANSITIONS.put(OrderStatus.PROCESSING, EnumSet.of(OrderStatus.SHIPPED));
        VALID_TRANSITIONS.put(OrderStatus.SHIPPED, EnumSet.of(OrderStatus.DELIVERED));
        VALID_TRANSITIONS.put(OrderStatus.DELIVERED, EnumSet.of(OrderStatus.REFUNDED));
        VALID_TRANSITIONS.put(OrderStatus.CANCELLED, EnumSet.noneOf(OrderStatus.class));
        VALID_TRANSITIONS.put(OrderStatus.REFUNDED, EnumSet.noneOf(OrderStatus.class));
    }

    public boolean canTransition(OrderStatus current, OrderStatus target) {
        Set<OrderStatus> allowed = VALID_TRANSITIONS.getOrDefault(current, EnumSet.noneOf(OrderStatus.class));
        return allowed.contains(target);
    }

    public Order transition(Order order, OrderStatus targetStatus) {
        if (!canTransition(order.getStatus(), targetStatus)) {
            throw new IllegalStateException(
                String.format("Cannot transition order %s from %s to %s",
                    order.getOrderNumber(), order.getStatus(), targetStatus)
            );
        }

        log.info("Order {} transitioning from {} to {}", order.getOrderNumber(), order.getStatus(), targetStatus);
        order.setStatus(targetStatus);
        return order;
    }

    public Set<OrderStatus> getAllowedTransitions(OrderStatus current) {
        return VALID_TRANSITIONS.getOrDefault(current, EnumSet.noneOf(OrderStatus.class));
    }
}
