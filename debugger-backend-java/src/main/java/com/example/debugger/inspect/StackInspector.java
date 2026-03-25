package com.example.debugger.inspect;

import com.example.debugger.protocol.ProtocolException;
import com.sun.jdi.AbsentInformationException;
import com.sun.jdi.LocalVariable;
import com.sun.jdi.Location;
import com.sun.jdi.Method;
import com.sun.jdi.StackFrame;
import com.sun.jdi.ThreadReference;
import com.sun.jdi.Value;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class StackInspector {
    private final ValueRenderer valueRenderer = new ValueRenderer();

    public Map<String, Object> listArguments(ThreadReference thread) {
        StackFrame frame = topFrame(thread);
        try {
            Map<String, Object> result = new LinkedHashMap<>();
            List<Value> values = frame.getArgumentValues();
            List<LocalVariable> arguments = frame.location().method().arguments();
            for (int i = 0; i < arguments.size(); i++) {
                result.put(arguments.get(i).name(), valueRenderer.render(values.get(i)));
            }
            return result;
        } catch (AbsentInformationException exception) {
            throw new ProtocolException("MISSING_DEBUG_INFO", "Method argument metadata is not available");
        }
    }

    public Map<String, Object> listVisibleVariables(ThreadReference thread) {
        StackFrame frame = topFrame(thread);
        try {
            Map<String, Object> result = new LinkedHashMap<>();
            for (LocalVariable variable : frame.visibleVariables()) {
                result.put(variable.name(), valueRenderer.render(frame.getValue(variable)));
            }
            return result;
        } catch (AbsentInformationException exception) {
            throw new ProtocolException("MISSING_DEBUG_INFO", "Local variable table is not available");
        }
    }

    public Map<String, Object> readVariable(ThreadReference thread, String name) {
        StackFrame frame = topFrame(thread);
        try {
            LocalVariable variable = frame.visibleVariableByName(name);
            if (variable == null) {
                throw new ProtocolException("VARIABLE_NOT_FOUND", "Variable not visible: " + name);
            }
            return valueRenderer.render(frame.getValue(variable));
        } catch (AbsentInformationException exception) {
            throw new ProtocolException("MISSING_DEBUG_INFO", "Local variable table is not available");
        }
    }

    public List<String> getStackTrace(ThreadReference thread, int maxFrames) {
        try {
            List<String> frames = new ArrayList<>();
            int frameCount = Math.min(thread.frameCount(), maxFrames);
            for (int i = 0; i < frameCount; i++) {
                StackFrame frame = thread.frame(i);
                Location location = frame.location();
                Method method = location.method();
                String sourceName = safeSourceName(location);
                frames.add(location.declaringType().name() + "." + method.name() + "(" + sourceName + ":" + location.lineNumber() + ")");
            }
            return frames;
        } catch (Exception exception) {
            throw new ProtocolException("STACK_TRACE_ERROR", exception.getMessage());
        }
    }

    public Map<String, Object> describeTopFrame(ThreadReference thread) {
        StackFrame frame = topFrame(thread);
        Location location = frame.location();
        Map<String, Object> metadata = new LinkedHashMap<>();
        metadata.put("threadName", thread.name());
        metadata.put("className", location.declaringType().name());
        metadata.put("methodName", location.method().name());
        metadata.put("sourceFile", safeSourceName(location));
        metadata.put("line", location.lineNumber());
        return metadata;
    }

    private StackFrame topFrame(ThreadReference thread) {
        try {
            return thread.frame(0);
        } catch (Exception exception) {
            throw new ProtocolException("NO_SUSPENDED_FRAME", "No suspended top frame is available");
        }
    }

    private String safeSourceName(Location location) {
        try {
            return location.sourceName();
        } catch (AbsentInformationException exception) {
            return "UnknownSource";
        }
    }
}

