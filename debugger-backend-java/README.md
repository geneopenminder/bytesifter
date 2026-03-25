# Java Debugger Backend

Java 21 backend that attaches to a JDWP-enabled JVM with JDI and communicates only over stdin/stdout using NDJSON.

## Build

```bash
./gradlew build
```

## Run directly

```bash
java -jar build/libs/debugger-backend-java.jar
```

The process waits for NDJSON commands on stdin and emits only NDJSON responses/events on stdout.

## Supported commands

- `ping`
- `attach`
- `setBreakpoint`
- `enableBreakpoint`
- `disableBreakpoint`
- `removeBreakpoint`
- `waitForEvent`
- `listArguments`
- `listVariables`
- `readVariable`
- `getStackTrace`
- `resume`
- `detach`
- `close`

## Breakpoint resolution

Breakpoints are resolved with:

- `className`: fully qualified class name
- `methodName`: used for validation/reporting
- `line`: exact source line number

If the class is not loaded yet, the backend defers installation until `ClassPrepareEvent`.

