# Demo Target App

Java 21 demo application intended for breakpoint testing.

Primary debuggable class:

```text
com.example.demo.OrderService
```

Primary debuggable method:

```text
processOrder(OrderRequest request, String traceId, int retryCount)
```

## Build

```bash
./gradlew build
```

## Run normally

```bash
java -jar build/libs/demo-target-app.jar
```

## Run with JDWP enabled

```bash
java \
  -agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:5005 \
  -jar build/libs/demo-target-app.jar
```

## Behavior

- Generates a synthetic order every second
- Calls `OrderController.handle(request)`
- `OrderController` calls `OrderService.processOrder(...)`
- Includes varied request data for useful breakpoint captures

## Likely breakpoint locations

- `com.example.demo.OrderService.processOrder`
- `com.example.demo.OrderController.handle`

