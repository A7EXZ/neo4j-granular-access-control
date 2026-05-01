# Диаграммы для отчета и презентации

## Архитектура прокси-сервиса

```mermaid
flowchart LR
    Client[Client application] --> API[FastAPI proxy]
    API --> Rewriter[QueryRewriter]
    API --> Executor[QueryExecutor]
    Rewriter --> PolicyManager[PolicyManager]
    PolicyManager --> PolicyGraph[(Neo4j Policy Graph)]
    Executor --> DataGraph[(Neo4j Data Graph)]
    API --> Audit[Audit log CSV]
```

## Pipeline обработки запроса

```mermaid
sequenceDiagram
    participant C as Client
    participant A as Proxy API
    participant R as QueryRewriter
    participant P as PolicyManager
    participant N as Neo4j
    participant L as Audit log

    C->>A: Cypher + user_id
    A->>R: classify action and extract target labels
    R->>P: request policies(user, labels, action)
    P->>N: query policy graph
    N-->>P: policy patterns
    P-->>R: applicable policies
    R-->>A: rewritten Cypher + decision
    alt dry_run or explain
        A-->>C: rewritten query and explanation
    else execute
        A->>N: secured Cypher
        N-->>A: records and counters
        A->>L: audit event
        A-->>C: protected result
    end
```

## Схема графа политик

```mermaid
flowchart LR
    User -->|HAS_ROLE| Role
    Role -->|ALLOWS| Policy
    Policy -->|APPLIES_TO| Target
    Policy -->|REQUIRES_PATTERN| Pattern
```

## Методология эксперимента

```mermaid
flowchart TD
    A[Initialize test graph] --> B[Export policy matrix]
    B --> C[Export scenario matrix]
    C --> D[Run unit tests]
    D --> E[Run 35 security scenarios]
    E --> F[Run benchmark with warm-up]
    F --> G[Generate charts]
    G --> H[Export experiment summary]
```
