# Design patterns

The application uses patterns from three categories: creational, structural,
and behavioral.

## UML class diagram

```mermaid
classDiagram
    class HealthPost {
        +repository
        +authentication_service
        +dispensing_service
        +stock_strategy
    }

    class AuthenticationService {
        -repository
        +authenticate(username, password)
    }

    class DispensingService {
        -repository
        +dispense(patient_id, medicine_id, quantity)
    }

    class HealthPostRepository {
        -connection_factory
        +authenticate(username, password)
        +dispense(patient_id, medicine_id, quantity)
    }

    class DatabaseFactory {
        +path
        +connect()
    }

    class SQLiteConnectionAdapter {
        -connection
        +execute()
        +executescript()
        +__enter__()
        +__exit__()
    }

    class LowStockStrategy {
        <<interface>>
        +is_low(stock, threshold)
    }

    class ThresholdLowStockStrategy {
        +is_low(stock, threshold)
    }

    class SQLiteConnection {
        <<external>>
    }

    HealthPost --> AuthenticationService
    HealthPost --> DispensingService
    HealthPost --> LowStockStrategy : selects
    AuthenticationService --> HealthPostRepository
    DispensingService --> HealthPostRepository
    HealthPostRepository --> DatabaseFactory : uses connect callable
    DatabaseFactory ..> SQLiteConnectionAdapter : creates
    SQLiteConnectionAdapter o--> SQLiteConnection : wraps
    LowStockStrategy <|.. ThresholdLowStockStrategy
```

## Patterns and rationale

### Factory — creational

- **Where:** `DatabaseFactory.connect()` creates a SQLite connection and wraps
  it in `SQLiteConnectionAdapter`.
- **Problem solved:** Centralizes database connection creation and keeps the
  path and construction details out of repository operations.
- **Alternative rejected:** Calling `sqlite3.connect()` directly in each
  database operation. That would repeat setup and couple each caller to
  SQLite-specific construction.

### Adapter — structural

- **Where:** `SQLiteConnectionAdapter` wraps a SQLite connection and exposes
  the operations the application uses (`execute`, `executescript`, and context
  management).
- **Problem solved:** Gives the application a consistent connection interface
  while delegating actual database work to the SQLite connection.
- **Alternative rejected:** Passing raw SQLite connections to application
  components. That would couple those components directly to the driver and
  its connection interface.

### Strategy — behavioral

- **Where:** `LowStockStrategy` defines the stock-check operation and
  `ThresholdLowStockStrategy` implements the `stock <= threshold` rule. The
  UI accepts a strategy and defaults to this implementation.
- **Problem solved:** Makes the low-stock decision replaceable without
  embedding the rule in UI rendering.
- **Alternative rejected:** Hard-coding the comparison directly in the UI.
  That would make changing or substituting the rule require editing UI logic.
