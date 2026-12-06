Project Structure

CLI-Application/
├── loyalty/
│   ├── api/
│   ├── domain/
│   │   ├── earn.py
│   │   ├── redeem.py
│   │   ├── tiers.py
│   │   ├── coupons.py
│   │   ├── expiry.py
│   │   └── liability.py
│   ├── jobs/
│   └── tests/
│       ├── unit/
│       ├── concurrency/
│       └── load/
└── scripts/
    └── seed.py