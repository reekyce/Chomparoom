# Room Rental Management System

A web-based Room Rental Management System developed using Python Flask and MySQL. The system helps room rental businesses manage rooms, tenants, bookings, payments, invoices, utilities, expenses, and financial reports.

## Features

### 1. Dashboard
- View total rooms, available rooms, and occupied rooms.
- Monitor tenant and booking information.
- View income, expenses, and net profit.
- View financial and occupancy charts.

### 2. Room Management
- Add, edit, view, and delete room information.
- Manage room numbers, floors, rental prices, and room capacity.
- Track room availability and occupancy status.
- Search and filter rooms.

### 3. Tenant Management
- Register and manage tenant information.
- Store tenant contact and identification details.
- View tenant rental history.
- Search and filter tenants.

### 4. Booking Management
- Create and manage room bookings.
- Track booking status.
- Prevent a tenant from booking multiple rooms at the same time.
- Prevent multiple tenants from booking the same room.

### 5. Payment and Invoice Management
- Record tenant payments.
- Generate invoices and payment receipts.
- Support USD and KHR currencies.
- Track paid, unpaid, partial, and overdue payments.

### 6. Water and Electricity Management
- Record water meter readings (m³).
- Record electricity meter readings (kWh).
- Calculate utility consumption and charges.
- Manage utility rates and billing periods.

### 7. Expense Management
- Record business expenses.
- Categorize and manage expenses.
- Monitor business costs.

### 8. User and Permission Management
- Administrator and Operator roles.
- Role-based access control.
- Operators manage their own records.
- Administrators can manage and monitor all operators.

### 9. Language and Theme
- English and Khmer language support.
- Light and dark themes.
- Responsive user interface.

## Technologies Used

| Category | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Database | MySQL |
| ORM | Flask-SQLAlchemy |
| Database Migration | Flask-Migrate |
| Authentication | Flask-Login |
| Form Handling | Flask-WTF, WTForms |
| Frontend | HTML, CSS, JavaScript |
| UI Framework | Bootstrap 5 |
| Icons | Bootstrap Icons |
| Database Driver | PyMySQL |

## Project Structure

```text
Room Rental/
│
├── app/
│   ├── models/
│   ├── routes/
│   ├── forms/
│   ├── services/
│   ├── templates/
│   ├── static/
│   └── __init__.py
│
├── migrations/
├── tests/
├── config.py
├── run.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/reekyce/Chomparoom.git
```

### 2. Navigate to the Project Folder

```bash
cd Chomparoom
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

Windows PowerShell:

```powershell
venv\Scripts\Activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Create the MySQL Database

Open MySQL Workbench and execute:

```sql
CREATE DATABASE room_rental
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

### 7. Configure Environment Variables

Create a `.env` file in the project root directory:

```env
SECRET_KEY=your_secret_key

DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=room_rental
```

Replace the example values with your local configuration.

**Important:** Never upload your `.env` file to GitHub.

### 8. Run Database Migrations

```bash
flask db upgrade
```

### 9. Run the Application

```bash
python run.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## User Roles

| Role | Description |
|---|---|
| Administrator | Manages operators and oversees the entire system. |
| Operator | Manages their own rooms, tenants, bookings, payments, and business records. |

## Database Rules

- Each operator can use their own room numbers.
- Room numbers must be unique within the same operator.
- Tenant identification numbers must be unique within the same operator.
- Different operators can use the same room number or tenant identification number.
- An active tenant can only rent one room at a time.
- A room can only be rented by one tenant at a time.

## Security

- Password hashing.
- Environment-based configuration.
- Role-based access control.
- CSRF protection.
- Operator-level data isolation.

## Project Purpose

The purpose of this project is to simplify room rental business operations, reduce manual work, improve data accuracy, and provide better control over rental information and financial transactions.

## Author

**Dara**

Room Rental Management System

Developed as an academic project.
