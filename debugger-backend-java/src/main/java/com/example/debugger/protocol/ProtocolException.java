package com.example.debugger.protocol;

public final class ProtocolException extends RuntimeException {
    private final String errorCode;

    public ProtocolException(String errorCode, String message) {
        super(message);
        this.errorCode = errorCode;
    }

    public String errorCode() {
        return errorCode;
    }
}

