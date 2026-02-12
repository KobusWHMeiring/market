# Sedgefield Farm E-Commerce System

A Django-based e-commerce and POS system for Sedgefield Farm, built with the H.D.T. Stack (HTMX, Django, Tailwind CSS).

## Features

### Phase 1 Complete ✓
- Master stock inventory system (track raw kg/count vs sales formats)
- Stock reservation system (15-minute cart holds)
- Complete audit trail for all stock changes
- Harvest Mode admin interface for quick stock entry
- Delivery zone management
- Product categories and image management

### Phase 2 In Progress
- Customer storefront with product browsing
- Session-based shopping cart with HTMX
- Real-time stock checking
- Playwright E2E testing

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+ (for Playwright tests)
- Redis (for Celery - optional for dev)

### Installation

1. **Clone and setup virtual environment:**
```bash
git clone <repo-url>
cd farmersmarket
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

3. **Install Playwright:**
```bash
npm install
npx playwright install chromium
```

4. **Setup environment:**
```bash
cp .env.example .env
# Edit .env with your settings
```

5. **Run migrations:**
```bash
python manage.py migrate
```

6. **Create superuser:**
```bash
python manage.py createsuperuser
```

7. **Run development server:**
```bash
python manage.py runserver
```

Access:
- Storefront: http://localhost:8000/
- Admin: http://localhost:8000/admin/
- Harvest Mode: http://localhost:8000/harvest/harvest/

### Running Tests

**Playwright E2E tests:**
```bash
npm test
```

**With UI mode:**
```bash
npm run test:ui
```

**Django unit tests:**
```bash
python manage.py test
```

### Celery (for background tasks)

**Run worker:**
```bash
celery -A sedgefield_farm worker -l info
```

**Run beat scheduler:**
```bash
celery -A sedgefield_farm beat -l info
```

## Project Structure

```
farmersmarket/
├── sedgefield_farm/        # Django project settings
├── store/                   # Main Django app
│   ├── models.py           # All data models
│   ├── admin.py            # Admin + Harvest Mode
│   ├── views.py            # Storefront views
│   ├── tasks.py            # Celery tasks
│   └── templates/          # HTML templates
├── e2e/                     # Playwright E2E tests
├── Product/                 # Implementation tracking
│   ├── Ready/              # Planned features
│   └── Done/               # Completed features
├── requirements.txt         # Python dependencies
├── package.json            # Node dependencies
└── playwright.config.ts    # Playwright configuration
```

## Master Stock System

The core innovation is tracking inventory at the raw product level:

- **Product**: Tracks raw stock (e.g., 50kg of Blueberries)
- **Variant**: Sales formats consuming from product stock
  - Punnet: 0.25kg consumption
  - Bucket: 1.0kg consumption
- **Available Stock**: `stock_quantity - reserved_quantity`
- **Cart Reservation**: 15-minute holds during checkout

Example:
```
Product: Blueberries (50kg in stock)
  Variant: Punnet (consumes 0.25kg) → 200 available
  Variant: Bucket (consumes 1.0kg) → 50 available
```

## Admin Features

### Harvest Mode (`/harvest/harvest/`)
Quick stock addition interface:
- Select product
- Enter quantity harvested
- Auto-creates audit trail entry
- Shows recent harvests

### Standard Admin (`/admin/`)
- Product management with inline variants/images
- Real-time stock display
- Stock adjustment history
- Order management
- Delivery zone configuration

## Testing Strategy

- **Playwright**: E2E tests for user workflows
- **Django Unit Tests**: Model logic and business rules
- **Manual**: POS system at market stall

## Deployment

See Phase 5 documentation for VPS deployment with:
- Ubuntu + Nginx + Gunicorn
- PostgreSQL database
- Redis for Celery
- SSL certificates

## License

ISC

## Support

For issues or questions, please refer to the PRD in `plan1.md`.
