Scripts

scripts/  
 ├── seed.sh # Seed mock data + set plans  
 ├── test-all.sh # Test every endpoint automatically  
 ├── generate-report.sh # Generate a weekly report and open in browser  
 └── cleanup.sh # Delete all data for fresh start

Usage

Seed test data (local):  
 ./scripts/seed.sh

Seed test data (production):  
 ./scripts/seed.sh https://your-railway-url.up.railway.app

Run full test suite:  
 ./scripts/test-all.sh
./scripts/test-all.sh https://your-railway-url.up.railway.app

Generate and preview a report:  
 ./scripts/generate-report.sh

Reset everything:  
 ./scripts/cleanup.sh

Test Accounts Created by seed.sh

┌───────────────┬──────────────────────┬─────────────┬─────────┬──────────────────────────────────┐  
 │ Account │ Email │ Password │ Plan │ What to test │  
 ├───────────────┼──────────────────────┼─────────────┼─────────┼──────────────────────────────────┤  
 │ UrbanThread │ hello@urbanthread.in │ urban123 │ Pro │ Chat, reports, all integrations │  
 ├───────────────┼──────────────────────┼─────────────┼─────────┼──────────────────────────────────┤  
 │ Aura Skincare │ ceo@auraskin.in │ aura123 │ Starter │ Reports only, chat blocked (403) │
├───────────────┼──────────────────────┼─────────────┼─────────┼──────────────────────────────────┤  
 │ GlowBite │ founder@glowbite.in │ glowbite123 │ Trial │ Full access for 14 days │
└───────────────┴──────────────────────┴─────────────┴─────────┴──────────────────────────────────┘
