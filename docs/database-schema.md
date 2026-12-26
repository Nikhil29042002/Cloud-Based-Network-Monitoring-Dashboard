# PostgreSQL data model

```mermaid
erDiagram
    DEVICES ||--o{ NETWORK_METRICS : produces
    DEVICES ||--o{ ALERTS : triggers
    ALERT_RULES o|--o{ ALERTS : classifies
    ALERTS ||--o{ NOTIFICATIONS : generates
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : performs
    DEVICES {
      int id PK
      inet ip UK
      macaddr mac UK
      jsonb state
    }
    NETWORK_METRICS {
      int device_id PK,FK
      timestamptz ts PK
      boolean available
    }
    ALERTS {
      int id PK
      int rule_id FK
      int device_id FK
      timestamptz resolved
    }
```

Alembic 001 creates the schema. PostgreSQL validates identities, relationships and metric ranges. Measurements carry UTC instants. SQLAlchemy Core reflects the live schema for device metrics. Composite keys enforce one measurement per device and instant and support a descending scan for each latest value in the current_devices view. A separate timestamp index supports range scans and retention. Deleting a device cascades through readings, incidents and messages. Removing a rule keeps incidents with a null rule reference. A partial unique index allows only one unresolved incident per device and rule.

The simulation row stores a monotonic step, last update and batch duration. Per-device JSON holds bounded drift and per-rule counters between restarts. The cleanup pass deletes up to 5,000 expired measurements per tick. At five seconds, 120 devices produce about 2.07 million samples per day before downtime and processing overhead. Monitor vacuum and disk growth. For larger installations use daily partitions and drop expired partitions.