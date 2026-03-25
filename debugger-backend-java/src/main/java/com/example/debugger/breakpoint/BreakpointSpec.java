package com.example.debugger.breakpoint;

import com.sun.jdi.ReferenceType;
import com.sun.jdi.request.BreakpointRequest;

public final class BreakpointSpec {
    private final String breakpointId;
    private final String className;
    private final String methodName;
    private final int line;
    private final boolean autoRemoveAfterHit;
    private BreakpointRequest request;
    private ReferenceType installedType;
    private boolean pending = true;

    public BreakpointSpec(String breakpointId, String className, String methodName, int line, boolean autoRemoveAfterHit) {
        this.breakpointId = breakpointId;
        this.className = className;
        this.methodName = methodName;
        this.line = line;
        this.autoRemoveAfterHit = autoRemoveAfterHit;
    }

    public String breakpointId() {
        return breakpointId;
    }

    public String className() {
        return className;
    }

    public String methodName() {
        return methodName;
    }

    public int line() {
        return line;
    }

    public boolean autoRemoveAfterHit() {
        return autoRemoveAfterHit;
    }

    public BreakpointRequest request() {
        return request;
    }

    public void attach(BreakpointRequest request, ReferenceType installedType) {
        this.request = request;
        this.installedType = installedType;
        this.pending = false;
    }

    public boolean isInstalled() {
        return request != null;
    }

    public boolean isPending() {
        return pending;
    }

    public ReferenceType installedType() {
        return installedType;
    }
}

