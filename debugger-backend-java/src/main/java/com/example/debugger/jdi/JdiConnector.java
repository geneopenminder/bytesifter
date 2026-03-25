package com.example.debugger.jdi;

import com.example.debugger.protocol.ProtocolException;
import com.sun.jdi.Bootstrap;
import com.sun.jdi.VirtualMachine;
import com.sun.jdi.connect.AttachingConnector;
import com.sun.jdi.connect.Connector;
import com.sun.jdi.connect.IllegalConnectorArgumentsException;
import java.io.IOException;
import java.util.Map;

public final class JdiConnector {
    public VirtualMachine attach(String host, int port) {
        AttachingConnector connector = Bootstrap.virtualMachineManager()
            .attachingConnectors()
            .stream()
            .filter(candidate -> "com.sun.jdi.SocketAttach".equals(candidate.name()))
            .findFirst()
            .orElseThrow(() -> new ProtocolException("CONNECTOR_NOT_FOUND", "SocketAttach connector is unavailable"));

        Map<String, Connector.Argument> arguments = connector.defaultArguments();
        arguments.get("hostname").setValue(host);
        arguments.get("port").setValue(String.valueOf(port));
        try {
            return connector.attach(arguments);
        } catch (IOException | IllegalConnectorArgumentsException exception) {
            throw new ProtocolException("ATTACH_FAILED", exception.getMessage());
        }
    }
}
