

# ShopCloud — AWS-Ready Django E-Commerce Platform

A complete, modular, responsive e-commerce web application built with **Python 3.12+**, **Django**, and **Bootstrap 5**. Engineered to run locally at **₹0 cost** using SQLite, local media storage, and sandboxed payment/AWS fallbacks, while remaining deployment-ready for **AWS (EC2, VPC, RDS, S3, SNS, Lambda, DynamoDB, and SES)**.

---

## 1. Architecture Overview

### Local Development Mode (`AWS_ENABLED=False`, `DB_ENGINE=sqlite`)
- **Database:** SQLite (`db.sqlite3`)
- **Media Storage:** Local filesystem (`media/`)
- **Notifications & Logs:** Recorded in `OrderEvent` (DB) + structured Python logging + Django Console Email Backend
- **Payments:** Local Mock Gateway (`PAYMENT_PROVIDER=mock`) with server-side verification

### AWS Production Architecture (`AWS_ENABLED=True`, `DB_ENGINE=postgresql`)
```mermaid
flowchart LR
    User["Customer / Admin Browser"] -->|"HTTPS"| Nginx["Nginx Reverse Proxy (EC2 Public Subnet)"]
    Nginx -->|"Unix Socket"| Gunicorn["Gunicorn + Django App (EC2)"]
    Gunicorn -->|"SQL / SSL (Private Subnet)"| RDS["Amazon RDS (PostgreSQL)"]
    Gunicorn -->|"Media Uploads (IAM Role)"| S3["Amazon S3 Bucket"]
    Gunicorn -->|"Publish Order Events"| SNS["Amazon SNS Topic"]
    SNS -->|"Trigger"| LambdaLogger["AWS Lambda: order_logger"]
    SNS -->|"Trigger"| LambdaEmail["AWS Lambda: email_processor"]
    LambdaLogger -->|"PutItem (order_id, event_timestamp)"| DynamoDB["Amazon DynamoDB (order-logs)"]
    LambdaEmail -->|"SendEmail"| SES["Amazon SES (Verified Identity)"]
    Gunicorn -.->|"Direct Fallback / Optional"| SES
```

---

## 2. Technology Stack

- **Backend:** Python 3.12+ (tested on 3.14.8), Django 6.1.4
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons
- **Database:** SQLite (local dev) / PostgreSQL on Amazon RDS (production)
- **Cloud & DevOps:** `boto3`, `django-storages`, `whitenoise`, `gunicorn`, Nginx
- **AWS Services (Optional):** EC2, VPC, RDS, S3, SNS, Lambda, DynamoDB, SES

---

## 3. Project Structure

```text
e:\AWS_1\
├── manage.py
├── requirements.txt
├── .env.example
├── config/
│   ├── settings.py             # Environment-driven local vs AWS configuration
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── accounts/               # Registration, login, password reset, profile, addresses
│   ├── products/               # Categories, products, search, filters, demo seeder
│   ├── cart/                   # Session + DB cart, stock validation, login cart merge
│   ├── orders/                 # Atomic checkout, order history, ownership-enforced tracking
│   ├── payments/               # Mock, Stripe & Razorpay-ready gateway + HMAC webhook verification
│   ├── dashboard/              # Staff-restricted Admin Dashboard (KPIs, CRUD, inventory, orders)
│   └── notifications/          # OrderEvent audit log & SNS/DynamoDB/SES orchestrator
├── integrations/
│   ├── aws_s3.py               # Optional S3 media storage backend
│   ├── aws_sns.py              # SNS publisher with local fallback
│   ├── aws_dynamodb.py         # DynamoDB order-logs client with local fallback
│   └── aws_ses.py              # SES email sender with Django backend fallback
├── aws_lambda/
│   ├── order_logger/handler.py # Lambda: SNS -> DynamoDB order-logs
│   └── email_processor/handler.py # Lambda: SNS -> SES confirmation email
├── deploy/
│   ├── gunicorn.service        # Systemd unit for EC2
│   └── nginx.conf              # Nginx reverse proxy config for EC2
├── templates/                  # Bootstrap 5 responsive templates
├── static/                     # Custom CSS & JS
└── media/                      # Local uploaded product images
```

---

## 4. Local Setup & Installation

### 1. Clone and Create Virtual Environment
```powershell
git clone <your-repo-url>
cd AWS_1
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(On Linux/macOS: `source .venv/bin/activate`)*

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
By default, `.env` runs in local **₹0 AWS mode** (`DB_ENGINE=sqlite`, `AWS_ENABLED=False`, `PAYMENT_PROVIDER=mock`).

### 4. Run Database Migrations
```powershell
python manage.py migrate
```

### 5. Create Superuser (for Admin Dashboard)
```powershell
python manage.py createsuperuser
```

### 6. Seed Sample Catalog (Optional)
```powershell
python manage.py seed_demo
```

### 7. Start the Local Development Server
```powershell
python manage.py runserver
```
Visit:
- Storefront: `http://127.0.0.1:8000/`
- Admin Dashboard (staff users): `http://127.0.0.1:8000/dashboard/`
- Django Built-in Admin: `http://127.0.0.1:8000/django-admin/`

---

## 5. Running Automated Tests

Run the full test suite (13 tests covering auth, catalog, search, cart, atomic checkout, stock updates, authorization, payment webhook HMAC verification, notifications, and Lambda handlers):

```powershell
python manage.py test -v 2
```

---

## 6. AWS Integration Configuration

When you are ready to connect AWS services, update `.env`:

1. **Amazon RDS (PostgreSQL):**
   - Uncomment `psycopg[binary]` in `requirements.txt` and install it.
   - Set `DB_ENGINE=postgresql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT=5432`, `DB_SSL_MODE=require`.
2. **Amazon S3:**
   - Set `AWS_ENABLED=True`, `USE_S3=True`, `AWS_STORAGE_BUCKET_NAME=<your-bucket>`.
   - Attach an IAM Instance Profile to EC2 with `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` permissions on that bucket.
3. **Amazon SNS + Lambda + DynamoDB:**
   - Create DynamoDB table `ecommerce-order-logs` with Partition Key `order_id` (String) and Sort Key `event_timestamp` (String).
   - Deploy `aws_lambda/order_logger/handler.py` and `aws_lambda/email_processor/handler.py` and subscribe both to your SNS topic.
   - Set `AWS_SNS_ORDER_TOPIC_ARN` and `AWS_DYNAMODB_ORDER_LOGS_TABLE` in `.env`.
4. **Amazon SES:**
   - Verify your sender email/domain in SES, set `USE_SES=True` and `AWS_SES_SENDER_EMAIL`.
5. **EC2 (Gunicorn + Nginx):**
   - Use `deploy/gunicorn.service` and `deploy/nginx.conf` as templates on Ubuntu EC2.
   - Set `DJANGO_DEBUG=False` and configure `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.

---

## 7. AWS Cost & Budget Notice (Important)

> **Warning:** Do not assume Free Tier eligibility. Creating AWS infrastructure can incur monthly charges even with low traffic:
> - **EC2:** Billed per hour/second when running (e.g., `t3.micro` / `t3.small`).
> - **Amazon RDS (PostgreSQL):** Billed per instance hour + EBS storage + backups.
> - **NAT Gateway / ALB:** Billed hourly plus per-GB data processing (NAT Gateways are ~\$32+/month even when idle).
> - **Amazon S3 / DynamoDB / SNS / Lambda / SES:** Usage-based pricing after any applicable free allowances.
>
> Keep `AWS_ENABLED=False` and `DB_ENGINE=sqlite` during local development to guarantee **₹0 AWS cost**.
