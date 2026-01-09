#!/bin/bash
set -e

# Elasticsearch Log Injector - Docker Entrypoint Script
# This script handles environment variable configuration and startup

# Build command arguments from environment variables
build_args() {
    local args=""

    # Elasticsearch connection
    if [ -n "$ELASTICSEARCH_HOSTS" ]; then
        args="$args --hosts $ELASTICSEARCH_HOSTS"
    fi

    if [ -n "$ELASTICSEARCH_USERNAME" ]; then
        args="$args --username $ELASTICSEARCH_USERNAME"
    fi

    if [ -n "$ELASTICSEARCH_PASSWORD" ]; then
        args="$args --password $ELASTICSEARCH_PASSWORD"
    fi

    if [ -n "$ELASTICSEARCH_API_KEY" ]; then
        args="$args --api-key $ELASTICSEARCH_API_KEY"
    fi

    if [ -n "$ELASTICSEARCH_CA_CERTS" ]; then
        args="$args --ca-certs $ELASTICSEARCH_CA_CERTS"
    fi

    if [ "$ELASTICSEARCH_VERIFY_CERTS" = "false" ]; then
        args="$args --no-verify"
    fi

    # Injection settings
    if [ -n "$INJECTION_RATE" ] && [ "$INJECTION_RATE" != "0" ]; then
        args="$args --rate $INJECTION_RATE"
    fi

    if [ -n "$INJECTION_DURATION" ] && [ "$INJECTION_DURATION" != "0" ]; then
        args="$args --duration $INJECTION_DURATION"
    fi

    if [ -n "$INJECTION_COUNT" ] && [ "$INJECTION_COUNT" != "0" ]; then
        args="$args --count $INJECTION_COUNT"
    fi

    if [ -n "$INJECTION_BATCH_SIZE" ] && [ "$INJECTION_BATCH_SIZE" != "0" ]; then
        args="$args --batch-size $INJECTION_BATCH_SIZE"
    fi

    # Dashboard
    if [ "$ENABLE_DASHBOARD" = "false" ]; then
        args="$args --no-dashboard"
    fi

    # Config file
    if [ -n "$CONFIG_FILE" ] && [ -f "$CONFIG_FILE" ]; then
        args="$args --config $CONFIG_FILE"
    fi

    echo "$args"
}

# Print startup information
print_startup_info() {
    echo "========================================"
    echo "  Elasticsearch Log Injector"
    echo "  Version: 1.0.0"
    echo "========================================"
    echo ""
    echo "Configuration:"
    echo "  Elasticsearch Hosts: ${ELASTICSEARCH_HOSTS:-not set}"
    echo "  Username: ${ELASTICSEARCH_USERNAME:-not set}"
    echo "  API Key: ${ELASTICSEARCH_API_KEY:+[SET]}"
    echo "  Verify Certs: ${ELASTICSEARCH_VERIFY_CERTS:-true}"
    echo "  Injection Rate: ${INJECTION_RATE:-100} events/sec"
    echo "  Duration: ${INJECTION_DURATION:-unlimited}"
    echo "  Event Count: ${INJECTION_COUNT:-unlimited}"
    echo "  Dashboard: ${ENABLE_DASHBOARD:-true}"
    echo ""
}

# Main entrypoint logic
main() {
    # If the first argument is 'log-injector' or starts with '-', run the injector
    if [ "$1" = "log-injector" ] || [ "${1:0:1}" = "-" ]; then
        print_startup_info

        # Build arguments from environment
        ARGS=$(build_args)

        # If additional arguments were passed, append them
        if [ "$1" = "log-injector" ]; then
            shift
        fi

        echo "Starting log injection..."
        echo ""

        # Execute the log injector with built arguments and any additional args
        exec log-injector $ARGS "$@"
    else
        # Otherwise, execute whatever command was passed
        exec "$@"
    fi
}

main "$@"
