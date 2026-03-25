package com.example.demo;

public class Main {
    public static void main(String[] args) throws Exception {
        OrderController controller = new OrderController(new OrderService());
        int counter = 1;
        while (true) {
            OrderRequest request = DemoRequestFactory.next(counter);
            OrderResult result = controller.handle(request);
            System.out.println("processed order " + result.orderId() + " => " + result.message());
            counter++;
            Thread.sleep(1000);
        }
    }
}

