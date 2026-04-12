#!/bin/bash
# Seed mock data on any Strobee environment.
# Usage:
#   ./scripts/seed.sh                          # defaults to localhost:8001
#   ./scripts/seed.sh https://api.strobee.in   # production

API="${1:-http://localhost:8001}"
echo "=== Seeding Strobee at $API ==="

# 1. Seed mock brands
echo ""
echo "--- Seeding mock brands ---"
curl -s -X POST "$API/api/mock/seed" | python3 -m json.tool

echo ""
echo "=== Test Accounts ==="
echo "  GlowBite Snacks:  founder@glowbite.in / glowbite123"
echo "  Aura Skincare:    ceo@auraskin.in / aura123"
echo "  UrbanThread:      hello@urbanthread.in / urban123"

# 2. Login and get tokens
echo ""
echo "--- Getting tokens ---"
TOKEN_GB=$(curl -s "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"founder@glowbite.in","password":"glowbite123"}' | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token','FAILED'))" 2>/dev/null)

TOKEN_AU=$(curl -s "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"ceo@auraskin.in","password":"aura123"}' | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token','FAILED'))" 2>/dev/null)

TOKEN_UT=$(curl -s "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"hello@urbanthread.in","password":"urban123"}' | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token','FAILED'))" 2>/dev/null)

if [ "$TOKEN_GB" = "FAILED" ] || [ -z "$TOKEN_GB" ]; then
  echo "  ERROR: Login failed. Is the API running at $API?"
  exit 1
fi

echo "  GlowBite: OK"
echo "  Aura:     OK"
echo "  Urban:    OK"

# 3. Upgrade UrbanThread to pro (for chat testing)
echo ""
echo "--- Setting plans ---"
curl -s -X POST "$API/api/billing/plan" \
  -H "Authorization: Bearer $TOKEN_UT" \
  -H "Content-Type: application/json" \
  -d '{"plan":"pro"}' > /dev/null
echo "  UrbanThread → pro (chat enabled)"

curl -s -X POST "$API/api/billing/plan" \
  -H "Authorization: Bearer $TOKEN_AU" \
  -H "Content-Type: application/json" \
  -d '{"plan":"starter"}' > /dev/null
echo "  Aura → starter (reports only)"

echo "  GlowBite → trial (default)"

# 4. Verify
echo ""
echo "--- Verification ---"
echo -n "  Health: "
curl -s "$API/health" | python3 -c "import sys,json; d=json.load(sys.stdin); print('OK' if d.get('status')=='ok' else 'FAIL')"

echo -n "  GlowBite plan: "
curl -s "$API/api/billing/plan" -H "Authorization: Bearer $TOKEN_GB" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('plan','?'))"

echo -n "  Aura plan: "
curl -s "$API/api/billing/plan" -H "Authorization: Bearer $TOKEN_AU" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('plan','?'))"

echo -n "  UrbanThread plan: "
curl -s "$API/api/billing/plan" -H "Authorization: Bearer $TOKEN_UT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('plan','?'))"

echo -n "  UrbanThread integrations: "
curl -s "$API/api/integrations/" -H "Authorization: Bearer $TOKEN_UT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d.get('connected',[])), 'connected')"

echo ""
echo "=== Seed Complete ==="
echo ""
echo "Test in browser:"
echo "  $API/health"
echo ""
echo "Login credentials:"
echo "  Pro (chat+reports): hello@urbanthread.in / urban123"
echo "  Starter (reports):  ceo@auraskin.in / aura123"
echo "  Trial (14 days):    founder@glowbite.in / glowbite123"
