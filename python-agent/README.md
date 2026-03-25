# Python Agent

Python 3.11+ orchestration layer for:

- source indexing
- Ollama/Qwen planning
- Java backend process control
- debugger execution loop

## Run

```bash
python -m python_agent.cli \
  --source-root ../demo-target-app/src/main/java \
  --backend-jar ../debugger-backend-java/build/libs/debugger-backend-java.jar \
  --ollama-timeout 120 \
  --model qwen3:8b
```

Then enter a request, for example:

```text
Connect to JDWP host 127.0.0.1 port 5005 and read through a breakpoint all arguments for class OrderService method processOrder 
```

## Demos

- `scripts/demo_source_index.py`
- `scripts/demo_planner.py`
- `scripts/demo_debugger.py`

## Tests

```bash
python -m unittest discover -s tests
```
