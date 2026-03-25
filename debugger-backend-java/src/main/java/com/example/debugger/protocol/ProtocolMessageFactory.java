package com.example.debugger.protocol;

import java.util.LinkedHashMap;
import java.util.Map;

public final class ProtocolMessageFactory {
    private ProtocolMessageFactory() {
    }

    public static Map<String, Object> response(String requestId, Map<String, Object> payload) {
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("type", "response");
        response.put("requestId", requestId);
        response.put("ok", Boolean.TRUE);
        response.putAll(payload);
        return response;
    }

    public static Map<String, Object> error(String requestId, String errorCode, String message) {
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("type", "error");
        response.put("requestId", requestId);
        response.put("errorCode", errorCode);
        response.put("message", message);
        return response;
    }

    public static Map<String, Object> event(String eventType, Map<String, Object> payload) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("type", "event");
        event.put("event", eventType);
        event.putAll(payload);
        return event;
    }
}

