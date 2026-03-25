package com.example.demo;

public final class DemoRequestFactory {
    private DemoRequestFactory() {
    }

    public static OrderRequest next(int counter) {
        boolean vip = counter % 3 == 0;
        String customerName = vip ? "VIP Alice " + counter : "Customer " + counter;
        String region = counter % 2 == 0 ? "EU" : "US";
        String priority = counter % 4 == 0 ? "HIGH" : "NORMAL";
        double amount = counter % 6 == 0 ? 1250.0 : 125.0 + counter;
        PaymentInfo paymentInfo = counter % 7 == 0 ? null : new PaymentInfo("pay-" + counter, counter % 2 == 0 ? "stripe" : "adyen");
        Customer customer = new Customer("customer-" + counter, customerName, region, vip);
        return new OrderRequest("order-" + counter, customer, amount, priority, paymentInfo);
    }
}
