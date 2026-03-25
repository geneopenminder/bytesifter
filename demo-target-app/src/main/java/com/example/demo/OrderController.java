package com.example.demo;

import java.util.concurrent.atomic.AtomicInteger;

public class OrderController {
    private final OrderService orderService;
    private final AtomicInteger requestCounter = new AtomicInteger();

    public OrderController(OrderService orderService) {
        this.orderService = orderService;
    }

    public OrderResult handle(OrderRequest request) {
        int sequence = requestCounter.incrementAndGet();
        String traceId = "trace-" + sequence;
        int retryCount = sequence % 5 == 0 ? 2 : 0;
        return orderService.processOrder(request, traceId, retryCount);
    }
}

