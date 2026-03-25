package com.example.debugger.main;

public final class Main {
    private Main() {
    }

    public static void main(String[] args) throws Exception {
        new JsonProtocolLoop().run();
    }
}
