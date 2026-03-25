package com.example.demo;

public record OrderRequest(
    String id,
    Customer customer,
    double amount,
    String priority,
    PaymentInfo paymentInfo
) {
}

