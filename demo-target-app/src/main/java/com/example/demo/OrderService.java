package com.example.demo;

public class OrderService {
    public OrderResult processOrder(OrderRequest request, String traceId, int retryCount) {
        String customerId = request.customer().customerId();
        String customerName = request.customer().customerName();
        double amount = request.amount();
        String priority = request.priority();
        String region = request.customer().region();
        boolean isVip = request.customer().vip() || customerName.contains("VIP");
        String validationMessage = amount > 0 ? "VALID" : "INVALID";
        double normalizedAmount = region.equals("EU") ? amount * 0.92 : amount;
        String paymentToken = request.paymentInfo() == null ? "NO_PAYMENT" : request.paymentInfo().paymentToken();
        double discount = isVip ? normalizedAmount * 0.15 : 0.0;

        if (priority.equals("HIGH") && retryCount > 0) {
            validationMessage = validationMessage + "_RETRY";
        }
        if (request.paymentInfo() == null) {
            validationMessage = validationMessage + "_MANUAL_PAYMENT";
        }
        if (normalizedAmount > 1000) {
            discount += 25.0;
        }

        double finalAmount = normalizedAmount - discount;
        String message = "traceId=" + traceId + ", customer=" + customerName + ", token=" + paymentToken + ", status=" + validationMessage;
        return new OrderResult(request.id(), true, message, finalAmount);
    }
}

