#!/bin/bash
# Delete all test data and reset the database.
# WARNING: This deletes everything. Only use for fresh start.
# Usage:
#   ./scripts/cleanup.sh                          # defaults to localhost DB
#   ./scripts/cleanup.sh production               # prompts for confirmation

MODE="${1:-local}"

if [ "$MODE" = "production" ]; then
  echo "⚠️  WARNING: This will delete ALL data in the production database!"
  read -p "Type 'DELETE EVERYTHING' to confirm: " CONFIRM
  if [ "$CONFIRM" != "DELETE EVERYTHING" ]; then
    echo "Aborted."
    exit 0
  fi
fi

echo "=== Cleaning up Strobee database ==="

psql -U shubham -d adgrow -c "
  DELETE FROM weekly_reports;
  DELETE FROM conversations;
  DELETE FROM csv_uploads;
  DELETE FROM snapshots;
  DELETE FROM integrations;
  DELETE FROM brands;
" 2>&1

echo ""
echo "=== All data deleted ==="
echo "Run ./scripts/seed.sh to re-seed mock data"
