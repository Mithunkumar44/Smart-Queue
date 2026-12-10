# Smart Queue Management System

A smart appointment scheduling and queue management system built using **Python, Django REST Framework, and MySQL**.

Smart Queue simplifies appointment booking and queue management for hospitals, clinics, banks, and other service-based organizations. It supports multiple organizations and branches, scheduled appointments, walk-in tokens, live queue tracking, and estimated waiting-time calculations.

## 🚀 Features

### 1. User Authentication
- Custom email-based user authentication.
- JWT authentication using SimpleJWT.
- Access and refresh token management.
- Role-based access control.
- Customer and organization administrator access.

### 2. Organization Management
- Organization registration.
- Organization approval and rejection.
- Organization administrator membership.
- Support for multiple organization types.

### 3. Branch Management
- Multiple branches under one organization.
- Branch creation and management.
- Branch activation and deactivation.

### 4. Service Management
- Create and manage services.
- Configure average service duration.
- Branch-specific services.
- Service activation and deactivation.

### 5. Appointment Scheduling
- Configure weekly service schedules.
- Generate available appointment slots.
- Validate appointment dates and times.
- Prevent duplicate scheduled bookings.
- Appointment cancellation.

### 6. Walk-in Queue Management
- Generate sequential daily queue tokens.
- View current queue.
- Call the next waiting customer.
- Mark appointments as completed.
- Mark customers as no-show.

### 7. Queue Position and Waiting-Time Estimation
- Calculate customer queue position.
- Identify people waiting ahead.
- Estimate waiting time.
- Use historical appointment completion times.
- Fall back to configured service duration when sufficient historical data is unavailable.

### 8. Organization Dashboard
- View total appointments.
- Monitor waiting customers.
- Track currently serving customers.
- View completed, cancelled, and no-show appointments.
- Compare scheduled and walk-in appointments.
- View service-wise statistics.
- Filter dashboard statistics by branch.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| Django REST Framework | REST API development |
| MySQL | Relational database |
| SimpleJWT | JWT authentication |
| Django ORM | Database operations |
| python-dotenv | Environment variable management |
| Postman | API testing |
| Git & GitHub | Version control |

## 📂 Project Structure

```text
Smart-Queue/
│
├── accounts/
│   ├── migrations/
│   ├── models.py
│   ├── serializer.py
│   ├── views.py
│   └── urls.py
│
├── organizations/
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── permissions.py
│   ├── views.py
│   └── urls.py
│
├── branches/
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   └── urls.py
│
├── departments/
│
├── services/
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   └── urls.py
│
├── appointments/
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   └── urls.py
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── manage.py
├── requirements.txt
├── .env.example
└── .gitignore
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Mithunkumar44/Smart-Queue.git
cd Smart-Queue
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the following variables:

```env
SECRET_KEY=your-django-secret-key
DEBUG=True

DB_NAME=smart_queue_db
DB_USER=root
DB_PASSWORD=your-database-password
DB_HOST=localhost
DB_PORT=3306
```

Use your own MySQL database credentials.

**Important:** Never commit your actual `.env` file or production credentials to GitHub.

### 6. Create the MySQL database

Create a database in MySQL:

```sql
CREATE DATABASE smart_queue_db;
```

### 7. Apply migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. Create a superuser

```bash
python manage.py createsuperuser
```

### 9. Start the development server

```bash
python manage.py runserver
```

The backend will be available at:

http://127.0.0.1:8000/

## 🔗 Main API Endpoints

Base URL:

```text
http://127.0.0.1:8000/api/
```

| Module | Endpoint | Method |
|---|---|---|
| Customer Registration | `auth/register/` | POST |
| Login | `auth/login/` | POST |
| Refresh Token | `auth/refresh/` | POST |
| Logout | `auth/logout/` | POST |
| Organization Registration | `organizations/register/` | POST |
| Pending Organizations | `organizations/pending/` | GET |
| Branch Management | `branches/` | GET, POST |
| Service Management | `services/` | GET, POST |
| Service Schedules | `appointments/schedules/` | GET, POST |
| Available Slots | `appointments/available-slots/` | GET |
| Scheduled Booking | `appointments/book/` | POST |
| My Appointments | `appointments/my-appointments/` | GET |
| Walk-in Booking | `appointments/walk-in/` | POST |
| Queue | `appointments/queue/` | GET |
| My Queue Position | `appointments/queue/my-position/` | GET |
| Call Next Token | `appointments/queue/call-next/` | POST |
| Queue Status | `appointments/queue/status/` | GET |
| Organization Dashboard | `appointments/dashboard/` | GET |

All endpoint paths above are relative to `/api/`. Some endpoints require authentication and appropriate user permissions.

## 🔐 Authentication

Smart Queue uses JSON Web Token (JWT) authentication.

Login endpoint:

```text
POST /api/auth/login/
```

Example request:

```json
{
    "email": "customer@example.com",
    "password": "your-password"
}
```

Use the returned access token for protected endpoints:

```text
Authorization: Bearer <access_token>
```

## 🗄️ Database Design

The application uses Django ORM with MySQL.

Core entities include:

- User
- Organization
- OrganizationMembership
- Branch
- Service
- ServiceSchedule
- Appointment

The database uses relational relationships, model validation, and database constraints to maintain data integrity.

## 🧪 API Testing

APIs can be tested using Postman.

Testing includes:
- User registration and authentication.
- Organization registration and approval.
- Branch and service creation.
- Appointment slot availability.
- Scheduled appointment booking.
- Walk-in token generation.
- Queue management.
- Appointment cancellation.
- Dashboard statistics.

## 🎯 Project Objective

The objective of Smart Queue is to reduce manual queue management, simplify appointment scheduling, improve customer experience, and help organizations manage service operations efficiently.

## 👨‍💻 Developer

**Mithun Kumar S S**

GitHub: https://github.com/Mithunkumar44

Project Repository: https://github.com/Mithunkumar44/Smart-Queue

---

*Smart Queue – Simplifying Appointments and Queue Management.*
