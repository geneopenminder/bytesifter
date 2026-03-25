package com.example.debugger.breakpoint;

import com.example.debugger.protocol.ProtocolException;
import com.sun.jdi.AbsentInformationException;
import com.sun.jdi.Location;
import com.sun.jdi.ReferenceType;
import com.sun.jdi.VirtualMachine;
import com.sun.jdi.request.BreakpointRequest;
import com.sun.jdi.request.ClassPrepareRequest;
import com.sun.jdi.request.EventRequest;
import com.sun.jdi.request.EventRequestManager;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

public final class BreakpointManager {
    private final AtomicInteger nextId = new AtomicInteger(1);
    private final Map<String, BreakpointSpec> breakpoints = new LinkedHashMap<>();

    public BreakpointSpec createBreakpoint(VirtualMachine vm, String className, String methodName, int line, boolean autoRemoveAfterHit) {
        String breakpointId = "bp-" + nextId.getAndIncrement();
        BreakpointSpec spec = new BreakpointSpec(breakpointId, className, methodName, line, autoRemoveAfterHit);
        breakpoints.put(breakpointId, spec);
        installOrDefer(vm, spec);
        return spec;
    }

    public BreakpointSpec get(String breakpointId) {
        BreakpointSpec spec = breakpoints.get(breakpointId);
        if (spec == null) {
            throw new ProtocolException("BREAKPOINT_NOT_FOUND", "Unknown breakpoint: " + breakpointId);
        }
        return spec;
    }

    public void enable(String breakpointId) {
        BreakpointSpec spec = get(breakpointId);
        if (!spec.isInstalled()) {
            throw new ProtocolException("BREAKPOINT_PENDING", "Breakpoint is pending class preparation");
        }
        spec.request().enable();
    }

    public void disable(String breakpointId) {
        BreakpointSpec spec = get(breakpointId);
        if (spec.isInstalled()) {
            spec.request().disable();
        }
    }

    public void remove(VirtualMachine vm, String breakpointId) {
        BreakpointSpec spec = get(breakpointId);
        if (spec.isInstalled()) {
            vm.eventRequestManager().deleteEventRequest(spec.request());
        }
        breakpoints.remove(breakpointId);
    }

    public void onClassPrepared(VirtualMachine vm, ReferenceType referenceType) {
        for (BreakpointSpec spec : breakpoints.values()) {
            if (spec.className().equals(referenceType.name()) && spec.isPending()) {
                install(vm, spec, referenceType);
            }
        }
    }

    public void removeAfterHitIfRequested(VirtualMachine vm, BreakpointSpec spec) {
        if (spec.autoRemoveAfterHit()) {
            remove(vm, spec.breakpointId());
        }
    }

    private void installOrDefer(VirtualMachine vm, BreakpointSpec spec) {
        List<ReferenceType> loadedTypes = vm.classesByName(spec.className());
        if (!loadedTypes.isEmpty()) {
            install(vm, spec, loadedTypes.get(0));
            return;
        }
        EventRequestManager manager = vm.eventRequestManager();
        ClassPrepareRequest request = manager.createClassPrepareRequest();
        request.addClassFilter(spec.className());
        request.setSuspendPolicy(EventRequest.SUSPEND_ALL);
        request.putProperty("breakpointId", spec.breakpointId());
        request.enable();
    }

    private void install(VirtualMachine vm, BreakpointSpec spec, ReferenceType referenceType) {
        try {
            List<Location> locations = referenceType.locationsOfLine(spec.line());
            if (locations.isEmpty()) {
                throw new ProtocolException("LINE_NOT_FOUND", "No executable location for " + spec.className() + ":" + spec.line());
            }
            BreakpointRequest request = vm.eventRequestManager().createBreakpointRequest(locations.get(0));
            request.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
            request.putProperty("breakpointId", spec.breakpointId());
            request.enable();
            spec.attach(request, referenceType);
        } catch (AbsentInformationException exception) {
            throw new ProtocolException("MISSING_DEBUG_INFO", "Line information is not available for " + spec.className());
        }
    }

    public Map<String, Object> describe(BreakpointSpec spec) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("breakpointId", spec.breakpointId());
        payload.put("className", spec.className());
        payload.put("methodName", spec.methodName());
        payload.put("line", spec.line());
        payload.put("installed", spec.isInstalled());
        payload.put("pending", spec.isPending());
        return payload;
    }
}
