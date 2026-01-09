# Elasticsearch Log Injector

A powerful log injection tool for Elasticsearch v8 with real-time monitoring capabilities. Generate and inject various types of realistic log data for testing, development, and demonstration purposes.

## Features

- **Multiple Log Types**: Generate 5 different types of log data:
  - **Web Logs**: HTTP access logs with realistic request/response data
  - **System Logs**: Syslog-style system events (sshd, systemd, kernel, cron, etc.)
  - **Security Logs**: Security and audit events (authentication, authorization, intrusion detection)
  - **Application Logs**: Application-level logs with stack traces and distributed tracing
  - **Metrics**: System and container metrics (CPU, memory, disk, network)

- **Real-Time Monitoring Dashboard**: Rich terminal UI showing:
  - Elasticsearch cluster health and status
  - Live injection statistics (events/sec, totals, failures)
  - Per-generator breakdown
  - Index document counts and sizes
  - Rate history chart

- **ECS Compatible**: All generated logs follow the [Elastic Common Schema (ECS)](https://www.elastic.co/guide/en/ecs/current/index.html)

- **Configurable**: Flexible configuration via YAML file or command-line arguments

- **High Performance**: Multi-threaded architecture with bulk indexing

## Installation

### From Source

```bash
# Clone the repository
git clone https://github.com/example/datastream-injector.git
cd datastream-injector

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install -e .
```

### Requirements

- Python 3.10+
- Elasticsearch 8.x cluster

## Quick Start

1. **Start Elasticsearch** (if not already running):
   ```bash
   # Using Docker
   docker run -d --name elasticsearch \
     -p 9200:9200 \
     -e "discovery.type=single-node" \
     -e "xpack.security.enabled=false" \
     docker.elastic.co/elasticsearch/elasticsearch:8.11.0
   ```

2. **Run the injector**:
   ```bash
   # Basic usage (connects to localhost:9200)
   python -m src.cli --insecure

   # With authentication
   python -m src.cli --hosts https://localhost:9200 -u elastic -p changeme

   # Run for 5 minutes
   python -m src.cli --duration 300

   # Generate 10,000 events
   python -m src.cli --count 10000
   ```

## Docker

The easiest way to run the Log Injector is with Docker Compose, which includes a pre-configured Elasticsearch instance.

### Quick Start with Docker

```bash
# Clone the repository
git clone https://github.com/example/datastream-injector.git
cd datastream-injector

# Start Elasticsearch and the injector
docker compose up -d

# View logs
docker compose logs -f log-injector

# Stop all services
docker compose down
```

### With Kibana (for visualization)

```bash
# Start with Kibana included
docker compose --profile with-kibana up -d

# Access Kibana at http://localhost:5601
# Login: elastic / changeme
```

### Environment Variables

Copy `.env.example` to `.env` to customize settings:

```bash
cp .env.example .env
```

| Variable | Description | Default |
|----------|-------------|---------|
| `ELASTIC_PASSWORD` | Elasticsearch password | `changeme` |
| `KIBANA_PASSWORD` | Kibana system user password | `changeme` |
| `INJECTION_RATE` | Events per second | `100` |
| `INJECTION_DURATION` | Duration in seconds (0=unlimited) | `0` |
| `INJECTION_COUNT` | Total event count (0=unlimited) | `0` |
| `ENABLE_DASHBOARD` | Enable real-time dashboard | `true` |

### Docker Commands

```bash
# Build the image manually
docker build -t log-injector .

# Run standalone (connecting to external Elasticsearch)
docker run --rm -it \
  -e ELASTICSEARCH_HOSTS=http://your-es-host:9200 \
  -e ELASTICSEARCH_USERNAME=elastic \
  -e ELASTICSEARCH_PASSWORD=yourpassword \
  log-injector

# Run with custom rate and duration
docker run --rm -it \
  -e ELASTICSEARCH_HOSTS=http://elasticsearch:9200 \
  -e INJECTION_RATE=500 \
  -e INJECTION_DURATION=300 \
  log-injector

# Override command
docker run --rm -it log-injector log-injector --help
```

### Docker Compose Services

| Service | Port | Description |
|---------|------|-------------|
| `elasticsearch` | 9200 | Elasticsearch v8.12 |
| `kibana` | 5601 | Kibana (optional, use `--profile with-kibana`) |
| `log-injector` | - | Log injection application |

### Volumes

- `elasticsearch-data`: Persists Elasticsearch data
- `./config:/app/config`: Mount custom configuration

## Configuration

### Configuration File

Edit `config/settings.yaml` to customize behavior:

```yaml
elasticsearch:
  hosts:
    - "https://localhost:9200"
  username: "elastic"
  password: "changeme"
  verify_certs: false

indices:
  web_logs: "logs-web"
  system_logs: "logs-system"
  security_logs: "logs-security"
  application_logs: "logs-application"
  metrics: "metrics-system"

injection:
  rate_limit: 100      # events per second (0 = unlimited)
  batch_size: 50       # bulk indexing batch size
  flush_interval: 5    # seconds between flushes
  generators:
    web_logs: true
    system_logs: true
    security_logs: true
    application_logs: true
    metrics: true
```

### Command-Line Options

```
Elasticsearch Connection:
  --hosts HOST [HOST ...]   Elasticsearch hosts
  -u, --username USERNAME   Elasticsearch username
  -p, --password PASSWORD   Elasticsearch password
  --api-key KEY             Elasticsearch API key
  --ca-certs PATH           Path to CA certificates
  -k, --insecure            Disable SSL verification

Injection Settings:
  -d, --duration SECONDS    Run for specified duration
  -n, --count NUMBER        Stop after N events
  -r, --rate RATE           Events per second limit
  -b, --batch-size SIZE     Bulk indexing batch size
  --disable GENERATOR       Disable specific generator

Monitoring:
  --no-monitor              Disable monitoring dashboard
  --refresh INTERVAL        Dashboard refresh rate (seconds)

General:
  -c, --config PATH         Configuration file path
  -v, --verbose             Enable verbose logging
```

## Usage Examples

### Basic Injection

```bash
# Run with defaults
python -m src.cli

# Specify custom host
python -m src.cli --hosts https://es-cluster:9200 -u admin -p secret
```

### Controlled Injection

```bash
# Run for 10 minutes at 500 events/sec
python -m src.cli --duration 600 --rate 500

# Generate exactly 100,000 events
python -m src.cli --count 100000

# Only generate web and security logs
python -m src.cli --disable system_logs --disable application_logs --disable metrics
```

### Non-Interactive Mode

```bash
# Run without dashboard (useful for scripts/CI)
python -m src.cli --no-monitor --duration 60 --verbose
```

## Monitoring Dashboard

The real-time dashboard shows:

```
┌─────────────────────────────────────────────────────────────────┐
│ ELASTICSEARCH LOG INJECTOR | Real-Time Monitor                  │
├─────────────────────────────┬───────────────────────────────────┤
│ Elasticsearch Cluster       │ Injection Statistics              │
│ ─────────────────────────── │ ─────────────────────────────────│
│ Status:  CONNECTED          │ Runtime:     00:05:23            │
│ Cluster: my-cluster         │ Generated:   32,450              │
│ Health:  GREEN              │ Indexed:     32,448              │
│ Nodes:   3                  │ Failed:      2                   │
│ Shards:  15                 │ Current Rate: 102.3 evt/s        │
├─────────────────────────────┼───────────────────────────────────┤
│ Generator Statistics        │ Index Statistics                  │
│ ─────────────────────────── │ ─────────────────────────────────│
│ web_logs         6,489      │ logs-web         6,489   1.2 MB  │
│ system_logs      6,490      │ logs-system      6,490   1.1 MB  │
│ security_logs    6,490      │ logs-security    6,490   1.3 MB  │
│ application_logs 6,490      │ logs-application 6,490   1.4 MB  │
│ metrics          6,489      │ metrics-system   6,489   0.9 MB  │
├─────────────────────────────────────────────────────────────────┤
│ Rate History (events/sec)                                        │
│ ████████████████████████████████████████████████████████████    │
│ Max: 125.3/s  Current: 102.3/s  Min: 89.1/s                     │
└─────────────────────────────────────────────────────────────────┘
```

Press `Ctrl+C` to stop injection and view final statistics.

## Log Data Examples

### Web Log
```json
{
  "@timestamp": "2024-01-15T10:30:45.123Z",
  "http": {
    "request": { "method": "GET" },
    "response": { "status_code": 200, "bytes": 12543 }
  },
  "url": { "path": "/api/v1/users/1234" },
  "source": { "ip": "192.168.1.100" },
  "event": { "duration": 45000000 }
}
```

### Security Log
```json
{
  "@timestamp": "2024-01-15T10:30:45.123Z",
  "event": {
    "category": ["security", "authentication"],
    "outcome": "failure",
    "action": "login"
  },
  "user": { "name": "admin" },
  "source": { "ip": "10.0.0.50" },
  "risk": { "score": 75, "level": "high" }
}
```

### Application Log
```json
{
  "@timestamp": "2024-01-15T10:30:45.123Z",
  "log": { "level": "error", "logger": "com.app.service.PaymentService" },
  "message": "Failed to process payment for order ORD-123456",
  "service": { "name": "payment-service", "version": "2.1.0" },
  "trace": { "id": "abc123..." },
  "error": { "type": "ConnectionTimeoutException" }
}
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/

# Lint
ruff check src/

# Type check
mypy src/
```

## License

MIT License - see LICENSE file for details.
