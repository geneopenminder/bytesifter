# AI-Assisted Local JVM Debugger Workflow

This repository is a runnable local prototype for source-aware, LLM-assisted JVM debugging.

It contains:

- `debugger-backend-java/`: Java 21 + Gradle backend that attaches to a JDWP-enabled JVM with JDI and speaks NDJSON over stdio
- `python-agent/`: Python 3.11+ orchestration layer, source indexer, Ollama planner, and CLI
- `demo-target-app/`: Java 21 + Gradle demo target app that produces repeatable breakpoint hits

## End-to-end flow

1. Build the Java debugger backend.
2. Build the demo target app.
3. Run the demo target app with JDWP enabled on a host/port.
4. Ensure Ollama is running locally with `qwen3:8b`.
5. Run the Python agent with a source root.
6. Enter natural-language debug requests interactively in the CLI.
7. The Python layer indexes source, sends the request plus indexed source context to Ollama, validates the returned JSON plan against the source index, starts the Java backend, attaches over JDWP using the `host` and `port` returned by the LLM plan, installs a breakpoint by FQCN + line, waits for a hit, reads arguments/locals/stack, prints final JSON, and then accepts the next request.

## Repository layout

```text
debugger-backend-java/
python-agent/
demo-target-app/
README.md
```

## Build the Java backend

```bash
cd debugger-backend-java
./gradlew build
```

Output jar:

```text
debugger-backend-java/build/libs/debugger-backend-java.jar
```

Runtime note:

```text
The backend jar requires `java --add-modules jdk.jdi -jar ...` because JDI lives in the `jdk.jdi` module.
```

## Build the demo target app

```bash
cd demo-target-app
./gradlew build
```

Output jar:

```text
demo-target-app/build/libs/demo-target-app.jar
```

## Run the demo target JVM

```bash
cd demo-target-app
java \
  -agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:5005 \
  -jar build/libs/demo-target-app.jar
```

Primary debuggable class:

```text
com.example.demo.OrderService
```

Primary breakpoint method:

```text
processOrder
```

## Run Ollama locally

Example:

```bash
ollama serve
ollama pull qwen3:8b
```

The Python planner always calls Ollama and defaults to `qwen3:8b`, but the model name is configurable.

## Run the Python agent

```bash
cd python-agent
python -m python_agent.cli \
  --source-root ../demo-target-app/src/main/java \
  --backend-jar ../debugger-backend-java/build/libs/debugger-backend-java.jar
```

Then enter requests like:

```text
Connect to JDWP host 127.0.0.1 port 5005 and read through a breakpoint all arguments for class OrderService method processOrder

Connect to JDWP host 127.0.0.1 port 5005 and show customerName and amount for class OrderService method processOrder line 17

```

Verbose mode:

```bash
cd python-agent
python -m python_agent.cli \
  --source-root ../demo-target-app/src/main/java \
  --backend-jar ../debugger-backend-java/build/libs/debugger-backend-java.jar \
  --ollama-timeout 120 \
  --verbose
```

## Final output shape

The final CLI prints one structured JSON object similar to:

```json
{
  "status": "ok",
  "request": "Connect to JDWP host 127.0.0.1 port 5005 and read through a breakpoint all arguments for class OrderService method processOrder",
  "plan": {
    "host": "127.0.0.1",
    "port": 5005,
    "resolvedFqcn": "com.example.demo.OrderService",
    "methodName": "processOrder",
    "sourceFileName": "OrderService.java",
    "methodStartLine": 32
  },
  "breakpointResult": {
    "threadName": "main",
    "className": "com.example.demo.OrderService",
    "methodName": "processOrder",
    "sourceFile": "OrderService.java",
    "line": 32,
    "arguments": {},
    "variables": {},
    "stackTrace": []
  }
}
```

## Runtime resolution rule

Debugger runtime resolution uses:

- fully qualified class name
- method name
- exact line number

Source file path and file name are indexing metadata only. The Java backend resolves classes by FQCN and installs line breakpoints via `ReferenceType.locationsOfLine(lineNumber)`. If the class is not loaded yet, it waits for `ClassPrepareEvent` for the matching FQCN.

## Limitations

  - Runtime attach in this prototype is via JDWP host/port, not OS-level PID attach.
  - The user request and the LLM plan must include JDWP `host` and `port`.
- Java source parsing is heuristic and intentionally lightweight.
- Planning now depends on a working local Ollama server and an available model.
- Local variable visibility depends on debug information in compiled classes.
- The backend intentionally keeps stdout protocol-only JSON; logs go to stderr.

## Demo scripts and tests

- `python-agent/scripts/demo_source_index.py`
- `python-agent/scripts/demo_planner.py`
- `python-agent/scripts/demo_debugger.py`
- `python-agent/tests/`

## Session transcript

1. Start the demo target JVM with JDWP enabled.
2. Start Ollama.
3. Run the Python CLI.
4. Enter a request containing JDWP host and port plus the target class and method.
5. Wait for a generated `OrderService.processOrder(...)` call.
6. The CLI prints final JSON with the plan and captured breakpoint data.
7. Enter another request or type `exit`.

See the subproject READMEs for project-specific details.
