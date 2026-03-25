package com.example.debugger.session;

import com.example.debugger.breakpoint.BreakpointManager;
import com.example.debugger.breakpoint.BreakpointSpec;
import com.example.debugger.inspect.StackInspector;
import com.example.debugger.jdi.JdiConnector;
import com.example.debugger.protocol.ProtocolException;
import com.sun.jdi.ThreadReference;
import com.sun.jdi.VirtualMachine;
import com.sun.jdi.event.BreakpointEvent;
import com.sun.jdi.event.ClassPrepareEvent;
import com.sun.jdi.event.Event;
import com.sun.jdi.event.EventQueue;
import com.sun.jdi.event.EventSet;
import com.sun.jdi.event.VMDeathEvent;
import com.sun.jdi.event.VMDisconnectEvent;
import com.sun.jdi.request.EventRequest;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

public final class DebuggerSession {
    private final JdiConnector connector = new JdiConnector();
    private final BreakpointManager breakpointManager = new BreakpointManager();
    private final StackInspector stackInspector = new StackInspector();
    private final BlockingQueue<Map<String, Object>> eventQueue = new LinkedBlockingQueue<>();

    private VirtualMachine vm;
    private Thread eventThread;
    private volatile boolean running;
    private volatile ThreadReference suspendedThread;
    private volatile EventSet suspendedEventSet;
    private volatile String sessionState = "DETACHED";

    public synchronized Map<String, Object> attach(String host, int port) {
        if (vm != null) {
            throw new ProtocolException("ALREADY_ATTACHED", "A VM is already attached");
        }
        vm = connector.attach(host, port);
        sessionState = "ATTACHED";
        running = true;
        eventThread = new Thread(this::runEventLoop, "jdi-event-loop");
        eventThread.setDaemon(true);
        eventThread.start();
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("sessionState", sessionState);
        payload.put("description", vm.description());
        return payload;
    }

    public synchronized Map<String, Object> detach() {
        closeVm();
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("sessionState", sessionState);
        return payload;
    }

    public synchronized Map<String, Object> close() {
        closeVm();
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("sessionState", sessionState);
        return payload;
    }

    public synchronized Map<String, Object> setBreakpoint(String className, String methodName, int line, boolean autoRemoveAfterHit) {
        ensureAttached();
        BreakpointSpec spec = breakpointManager.createBreakpoint(vm, className, methodName, line, autoRemoveAfterHit);
        return breakpointManager.describe(spec);
    }

    public synchronized Map<String, Object> enableBreakpoint(String breakpointId) {
        ensureAttached();
        breakpointManager.enable(breakpointId);
        return Map.of("breakpointId", breakpointId, "enabled", Boolean.TRUE);
    }

    public synchronized Map<String, Object> disableBreakpoint(String breakpointId) {
        ensureAttached();
        breakpointManager.disable(breakpointId);
        return Map.of("breakpointId", breakpointId, "enabled", Boolean.FALSE);
    }

    public synchronized Map<String, Object> removeBreakpoint(String breakpointId) {
        ensureAttached();
        breakpointManager.remove(vm, breakpointId);
        return Map.of("breakpointId", breakpointId, "removed", Boolean.TRUE);
    }

    public Map<String, Object> waitForEvent(long timeoutMillis) {
        ensureAttached();
        try {
            Map<String, Object> event = timeoutMillis > 0
                ? eventQueue.poll(timeoutMillis, TimeUnit.MILLISECONDS)
                : eventQueue.take();
            if (event == null) {
                return Map.of("eventReceived", Boolean.FALSE);
            }
            return event;
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            throw new ProtocolException("WAIT_INTERRUPTED", "Interrupted while waiting for event");
        }
    }

    public Map<String, Object> listArguments() {
        return Map.of("arguments", stackInspector.listArguments(currentThread()));
    }

    public Map<String, Object> listVariables() {
        return Map.of("variables", stackInspector.listVisibleVariables(currentThread()));
    }

    public Map<String, Object> readVariable(String name) {
        return Map.of("variable", stackInspector.readVariable(currentThread(), name));
    }

    public Map<String, Object> getStackTrace(int maxFrames) {
        return Map.of("stackTrace", stackInspector.getStackTrace(currentThread(), maxFrames));
    }

    public synchronized Map<String, Object> resume() {
        if (suspendedEventSet == null) {
            throw new ProtocolException("NOT_SUSPENDED", "No suspended breakpoint event is active");
        }
        suspendedEventSet.resume();
        suspendedEventSet = null;
        suspendedThread = null;
        return Map.of("resumed", Boolean.TRUE);
    }

    private void runEventLoop() {
        EventQueue queue = vm.eventQueue();
        while (running) {
            try {
                EventSet eventSet = queue.remove();
                boolean handledBreakpoint = false;
                for (Event event : eventSet) {
                    if (event instanceof BreakpointEvent breakpointEvent) {
                        handledBreakpoint = true;
                        handleBreakpointEvent(eventSet, breakpointEvent);
                    } else if (event instanceof ClassPrepareEvent classPrepareEvent) {
                        breakpointManager.onClassPrepared(vm, classPrepareEvent.referenceType());
                        eventSet.resume();
                    } else if (event instanceof VMDisconnectEvent || event instanceof VMDeathEvent) {
                        sessionState = "DISCONNECTED";
                        running = false;
                        eventQueue.offer(Map.of("type", "event", "event", "vmDisconnected", "sessionState", sessionState));
                    }
                }
                if (!handledBreakpoint && running) {
                    eventSet.resume();
                }
            } catch (InterruptedException exception) {
                Thread.currentThread().interrupt();
                running = false;
            } catch (Exception exception) {
                eventQueue.offer(Map.of("type", "event", "event", "backendError", "message", exception.getMessage()));
            }
        }
    }

    private void handleBreakpointEvent(EventSet eventSet, BreakpointEvent breakpointEvent) {
        suspendedThread = breakpointEvent.thread();
        suspendedEventSet = eventSet;
        EventRequest request = breakpointEvent.request();
        String breakpointId = String.valueOf(request.getProperty("breakpointId"));
        BreakpointSpec spec = breakpointManager.get(breakpointId);
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("breakpointId", breakpointId);
        payload.putAll(stackInspector.describeTopFrame(breakpointEvent.thread()));
        payload.put("arguments", stackInspector.listArguments(breakpointEvent.thread()));
        payload.put("variables", stackInspector.listVisibleVariables(breakpointEvent.thread()));
        payload.put("stackTrace", stackInspector.getStackTrace(breakpointEvent.thread(), 20));
        payload.put("requestedMethodName", spec.methodName());
        payload.put("pendingResume", Boolean.TRUE);
        eventQueue.offer(withEnvelope("breakpointHit", payload));
        breakpointManager.removeAfterHitIfRequested(vm, spec);
    }

    private Map<String, Object> withEnvelope(String eventType, Map<String, Object> payload) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("type", "event");
        event.put("event", eventType);
        event.putAll(payload);
        return event;
    }

    private synchronized void closeVm() {
        running = false;
        if (vm != null) {
            try {
                vm.dispose();
            } catch (Exception ignored) {
            }
        }
        vm = null;
        suspendedThread = null;
        suspendedEventSet = null;
        sessionState = "DETACHED";
    }

    private void ensureAttached() {
        if (vm == null) {
            throw new ProtocolException("NOT_ATTACHED", "No VM is attached");
        }
    }

    private ThreadReference currentThread() {
        if (suspendedThread == null) {
            throw new ProtocolException("NOT_SUSPENDED", "No breakpoint hit is currently suspended");
        }
        return suspendedThread;
    }
}

