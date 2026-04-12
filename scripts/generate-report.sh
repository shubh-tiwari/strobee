#!/bin/bash
# Generate a weekly report for a test brand and open in browser.
# Usage:
#   ./scripts/generate-report.sh                          # defaults to localhost:8001
#   ./scripts/generate-report.sh https://api.strobee.in   # production

API="${1:-http://localhost:8001}"
EMAIL="${2:-hello@urbanthread.in}"
PASSWORD="${3:-urban123}"

echo "=== Generating Strobee Report ==="
echo "  API: $API"
echo "  Brand: $EMAIL"

# Login
TOKEN=$(curl -s "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)

if [ -z "$TOKEN" ]; then
  echo "  ERROR: Login failed"
  exit 1
fi
echo "  Login: OK"

# Get snapshot to verify data exists
echo "  Fetching data..."
SNAP=$(curl -s "$API/api/chat/snapshot?days=7" -H "Authorization: Bearer $TOKEN")
REVENUE=$(echo "$SNAP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('metrics',{}).get('total_revenue',0))" 2>/dev/null)
ALERTS=$(echo "$SNAP" | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d.get('alerts',[])))" 2>/dev/null)
echo "  Revenue: $REVENUE | Alerts: $ALERTS"

# Generate report via Python (need to run locally with DB access)
echo "  Generating report..."

cd /Users/shubham/projects/ml_tasks/llm_tracking/adgrow

poetry run python -c "
import asyncio
from service.database import SessionLocal
from service.reports.generator import generate_weekly_report
from service.db.crud import get_brand_by_email

async def run():
    async with SessionLocal() as db:
        brand = await get_brand_by_email(db, '$EMAIL')
        if not brand:
            print('Brand not found')
            return

        print(f'  Brand: {brand.name} ({brand.plan} plan)')
        result = await generate_weekly_report(str(brand.id), brand.name, db)

        print(f'  Summary length: {len(result[\"summary\"])} chars')
        print(f'  HTML length: {len(result[\"html\"])} chars')
        print(f'  Alerts: {len(result[\"report_data\"][\"alerts\"])}')

        wow = result['report_data'].get('wow')
        if wow:
            print(f'  Week-over-week changes: {len(wow)} metrics')
            for k, v in wow.items():
                arrow = 'up' if v['direction'] == 'up' else 'down'
                print(f'    {k}: {arrow} {abs(v[\"change_pct\"])}%')
        else:
            print(f'  Week-over-week: N/A (first report)')

        # Save HTML
        with open('/tmp/strobee_report.html', 'w') as f:
            f.write(result['html'])
        print(f'  Saved to /tmp/strobee_report.html')

asyncio.run(run())
" 2>&1

echo ""
echo "  Opening in browser..."
open /tmp/strobee_report.html 2>/dev/null || xdg-open /tmp/strobee_report.html 2>/dev/null

echo ""
echo "=== Done ==="
