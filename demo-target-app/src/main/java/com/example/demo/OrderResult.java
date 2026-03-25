package com.example.demo;

public record OrderResult(String orderId, boolean accepted, String message, double finalAmount) {
}

