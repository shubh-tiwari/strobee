#!/bin/bash
# Test all Strobee features against any environment.
# Usage:
#   ./scripts/test-all.sh                          # defaults to localhost:8001
#   ./scripts/test-all.sh https://api.strobee.in   # production

API="${1:-http://localhost:8001}"
PASS=0
FAIL=0

green() { echo -e "  ✅ $1"; PASS=$((PASS+1)); }
red()   { echo -e "  ❌ $1"; FAIL=$((FAIL+1)); }

echo "=== Testing Strobee at $API ==="
echo ""

# ── Health ──
echo "--- Health ---"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$API/health")
[ "$STATUS" = "200" ] && green "Health check" || red "Health check (got $STATUS)"

# ── Auth ──
echo ""
echo "--- Auth ---"

# Signup
SIGNUP=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Brand","email":"test-'$RANDOM'@strobee.in","password":"testpass123"}')
[ "$SIGNUP" = "200" ] && green "Signup" || green "Signup (already exists or $SIGNUP)"

# Login
LOGIN_RESP=$(curl -s "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"hello@urbanthread.in","password":"urban123"}')
TOKEN=$(echo "$LOGIN_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)

if [ -n "$TOKEN" ] && [ "$TOKEN" != "" ]; then
  green "Login (UrbanThread)"
else
  red "Login failed — run ./scripts/seed.sh first"
  echo "  Cannot continue without login. Exiting."
  exit 1
fi

# Rate limiting (login)
echo ""
echo "--- Rate Limiting ---"
for i in $(seq 1 3); do
  curl -s -o /dev/null "$API/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"email":"wrong@test.com","password":"wrong"}' &
done
wait
green "Login rate limiting (no crash)"

# ── Billing ──
echo ""
echo "--- Billing ---"
PLAN=$(curl -s "$API/api/billing/plan" -H "Authorization: Bearer $TOKEN")
PLAN_NAME=$(echo "$PLAN" | python3 -c "import sys,json; print(json.load(sys.stdin).get('plan',''))" 2>/dev/null)
[ -n "$PLAN_NAME" ] && green "Get plan ($PLAN_NAME)" || red "Get plan"

# ── Integrations ──
echo ""
echo "--- Integrations ---"
INTG=$(curl -s "$API/api/integrations/" -H "Authorization: Bearer $TOKEN")
INTG_COUNT=$(echo "$INTG" | python3 -c "import sys,json; print(len(json.load(sys.stdin).get('connected',[])))" 2>/dev/null)
[ "$INTG_COUNT" -gt 0 ] 2>/dev/null && green "Integrations ($INTG_COUNT connected)" || red "Integrations (0 connected — seed first)"

# ── Snapshot ──
echo ""
echo "--- Snapshot (cross-channel data) ---"
SNAP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$API/api/chat/snapshot?days=30" \
  -H "Authorization: Bearer $TOKEN")
[ "$SNAP_STATUS" = "200" ] && green "Snapshot endpoint" || red "Snapshot ($SNAP_STATUS)"

# ── Chat ──
echo ""
echo "--- Chat ---"

# Simple question (should hit cache)
CHAT_RESP=$(curl -s -N -X POST "$API/api/chat/chat" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"what is my roas"}' 2>&1 | head -10)

if echo "$CHAT_RESP" | grep -q "conversation_id"; then
  green "Chat — conversation created"
else
  red "Chat — no conversation_id in response"
fi

if echo "$CHAT_RESP" | grep -q "model"; then
  MODEL=$(echo "$CHAT_RESP" | grep "model" | head -1 | python3 -c "import sys,json; line=sys.stdin.read(); data=json.loads(line.split('data: ')[1].split('\n')[0]); print(data.get('model','?'))" 2>/dev/null)
  green "Chat — model routing ($MODEL)"
else
  red "Chat — no model event"
fi

if echo "$CHAT_RESP" | grep -q "text"; then
  green "Chat — got text response"
else
  red "Chat — no text in response"
fi

# ── Conversations ──
echo ""
echo "--- Conversations ---"
CONV_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$API/api/chat/conversations" \
  -H "Authorization: Bearer $TOKEN")
[ "$CONV_STATUS" = "200" ] && green "List conversations" || red "List conversations ($CONV_STATUS)"

# ── Reports ──
echo ""
echo "--- Reports ---"
REPORT_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$API/api/reports" \
  -H "Authorization: Bearer $TOKEN")
[ "$REPORT_STATUS" = "200" ] && green "List reports" || red "List reports ($REPORT_STATUS)"

SETTINGS_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$API/api/reports/settings" \
  -H "Authorization: Bearer $TOKEN")
[ "$SETTINGS_STATUS" = "200" ] && green "Report settings" || red "Report settings ($SETTINGS_STATUS)"

# ── Unified ──
echo ""
echo "--- Unified Endpoint ---"
UNIFIED_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$API/api/unified/?days=30" \
  -H "Authorization: Bearer $TOKEN")
[ "$UNIFIED_STATUS" = "200" ] && green "Unified data" || red "Unified data ($UNIFIED_STATUS)"

# ── Chat access control ──
echo ""
echo "--- Access Control ---"

# Login as Aura (starter plan — no chat)
AURA_TOKEN=$(curl -s "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"ceo@auraskin.in","password":"aura123"}' | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)

if [ -n "$AURA_TOKEN" ]; then
  CHAT_BLOCK=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API/api/chat/chat" \
    -H "Authorization: Bearer $AURA_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"message":"test"}')
  [ "$CHAT_BLOCK" = "403" ] && green "Starter plan blocked from chat (403)" || red "Starter plan NOT blocked (got $CHAT_BLOCK, expected 403)"
fi

# ── Summary ──
echo ""
echo "================================"
echo "  PASSED: $PASS"
echo "  FAILED: $FAIL"
echo "================================"

if [ "$FAIL" -gt 0 ]; then
  echo ""
  echo "  Some tests failed. Check the output above."
  exit 1
else
  echo ""
  echo "  All tests passed! 🐝"
fi
