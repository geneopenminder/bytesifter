package com.example.debugger.main;

import com.example.debugger.protocol.JsonParseException;
import com.example.debugger.protocol.ProtocolException;
import com.example.debugger.protocol.ProtocolMessageFactory;
import com.example.debugger.protocol.SimpleJson;
import com.example.debugger.session.DebuggerSession;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

public final class JsonProtocolLoop {
    private final DebuggerSession debuggerSession = new DebuggerSession();

    public void run() throws IOException {
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
             PrintWriter writer = new PrintWriter(System.out, true, StandardCharsets.UTF_8)) {
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isBlank()) {
                    continue;
                }
                Map<String, Object> response = handleLine(line);
                writer.println(SimpleJson.stringify(response));
                if ("closed".equals(response.get("state"))) {
                    break;
                }
            }
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> handleLine(String line) {
        String requestId = null;
        try {
            Object parsed = SimpleJson.parse(line);
            if (!(parsed instanceof Map<?, ?> rawMap)) {
                throw new ProtocolException("INVALID_REQUEST", "Top-level request must be an object");
            }
            Map<String, Object> request = (Map<String, Object>) rawMap;
            requestId = asString(request, "requestId", false);
            String command = asString(request, "command", true);
            return ProtocolMessageFactory.response(requestId, dispatch(command, request));
        } catch (ProtocolException exception) {
            return ProtocolMessageFactory.error(requestId, exception.errorCode(), exception.getMessage());
        } catch (JsonParseException exception) {
            return ProtocolMessageFactory.error(requestId, "INVALID_JSON", exception.getMessage());
        } catch (Exception exception) {
            return ProtocolMessageFactory.error(requestId, "INTERNAL_ERROR", exception.getMessage());
        }
    }

    private Map<String, Object> dispatch(String command, Map<String, Object> request) {
        return switch (command) {
            case "ping" -> Map.of("sessionState", "READY");
            case "attach" -> debuggerSession.attach(asString(request, "host", true), asInt(request, "port"));
            case "detach" -> debuggerSession.detach();
            case "setBreakpoint" -> debuggerSession.setBreakpoint(
                asString(request, "className", true),
                asString(request, "methodName", true),
                asInt(request, "line"),
                asBoolean(request, "autoRemoveAfterHit", false));
            case "enableBreakpoint" -> debuggerSession.enableBreakpoint(asString(request, "breakpointId", true));
            case "disableBreakpoint" -> debuggerSession.disableBreakpoint(asString(request, "breakpointId", true));
            case "removeBreakpoint" -> debuggerSession.removeBreakpoint(asString(request, "breakpointId", true));
            case "waitForEvent" -> debuggerSession.waitForEvent(asLong(request, "timeoutMillis", 0L));
            case "listArguments" -> debuggerSession.listArguments();
            case "listVariables" -> debuggerSession.listVariables();
            case "readVariable" -> debuggerSession.readVariable(asString(request, "name", true));
            case "getStackTrace" -> debuggerSession.getStackTrace(asInt(request, "maxFrames", 20));
            case "resume" -> debuggerSession.resume();
            case "close" -> closeResponse();
            default -> throw new ProtocolException("UNKNOWN_COMMAND", "Unsupported command: " + command);
        };
    }

    private Map<String, Object> closeResponse() {
        debuggerSession.close();
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("sessionState", "DETACHED");
        response.put("state", "closed");
        return response;
    }

    private String asString(Map<String, Object> request, String key, boolean required) {
        Object value = request.get(key);
        if (value == null) {
            if (required) {
                throw new ProtocolException("INVALID_REQUEST", "Missing field: " + key);
            }
            return null;
        }
        return String.valueOf(value);
    }

    private int asInt(Map<String, Object> request, String key) {
        return asInt(request, key, Integer.MIN_VALUE);
    }

    private int asInt(Map<String, Object> request, String key, int defaultValue) {
        Object value = request.get(key);
        if (value == null) {
            if (defaultValue == Integer.MIN_VALUE) {
                throw new ProtocolException("INVALID_REQUEST", "Missing field: " + key);
            }
            return defaultValue;
        }
        if (value instanceof Number number) {
            return number.intValue();
        }
        return Integer.parseInt(String.valueOf(value));
    }

    private long asLong(Map<String, Object> request, String key, long defaultValue) {
        Object value = request.get(key);
        if (value == null) {
            return defaultValue;
        }
        if (value instanceof Number number) {
            return number.longValue();
        }
        return Long.parseLong(String.valueOf(value));
    }

    private boolean asBoolean(Map<String, Object> request, String key, boolean defaultValue) {
        Object value = request.get(key);
        if (value == null) {
            return defaultValue;
        }
        if (value instanceof Boolean bool) {
            return bool;
        }
        return Boolean.parseBoolean(String.valueOf(value));
    }
}

