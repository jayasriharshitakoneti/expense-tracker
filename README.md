# Expense Tracker Application

A comprehensive expense tracking application that allows users to manage their finances, categorize expenses, set budgets, and analyze spending patterns.

## Features

- **User Authentication**: Secure registration and login system
- **Transaction Management**: Add, edit, and categorize transactions
- **Budget Tracking**: Set budgets for different categories and monitor spending
- **Automated Categorization**: Create rules to automatically categorize transactions
- **File Import**: Import transactions from CSV, PDF, and OFX files
- **Analytics Dashboard**: Visualize spending patterns and budget adherence
- **Responsive Design**: Works seamlessly on desktop and mobile devices

## Technology Stack

### Backend
- **Framework**: FastAPI
- **Database**: MySQL with SQLAlchemy ORM
- **Authentication**: JWT tokens
- **File Processing**: PyPDF2, OFXParse, csv
- **Testing**: pytest

### Frontend
- **Framework**: React with TypeScript
- **Routing**: React Router
- **State Management**: React Query
- **UI Components**: Headless UI, Heroicons
- **Styling**: Tailwind CSS
- **Testing**: Vitest, React Testing Library

### Infrastructure
- **Containerization**: Docker and Docker Compose
- **Database Migrations**: Alembic

## Quick Start

### Prerequisites
- Docker and Docker Compose installed
- MySQL installed locally (version 8.0+)
- MySQL Workbench (optional, for database management)
- Node.js (for local frontend development)

### Using Docker Compose (Recommended)

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/expense-tracker.git
   cd expense-tracker
   ```

2. Create a copy of the environment file:
   ```bash
   cp .env.example .env
   ```

3. Start the application:
   ```bash
   docker-compose up -d
   ```

4. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8001
   - API Documentation: http://localhost:8001/docs

5. Seed the database with demo data:
   ```bash
   docker-compose exec backend python scripts/seed_demo_data.py
   ```

   You can then log in with:
   - Email: demo@example.com
   - Password: password

### Local Development

#### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd app/backend
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   cp ../../.env.example ../../.env
   ```

5. Make sure your local MySQL instance is running and accessible

6. Run database migrations:
   ```bash
   alembic upgrade head
   ```

7. Start the development server:
   ```bash
   uvicorn app.main:app --reload
   ```

#### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd app/frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```

## Database Management with MySQL Workbench

MySQL Workbench is a visual database design tool that integrates SQL development, administration, database design, creation, and maintenance into a single IDE.

### Connecting to the Database

1. Open MySQL Workbench
2. Click the "+" button to create a new connection
3. Configure the connection with the following settings:
   - **Connection Name**: Expense Tracker (or any name you prefer)
   - **Hostname**: 127.0.0.1
   - **Port**: 3306
   - **Username**: root
   - **Password**: Root@123
   - **Default Schema**: expense_tracker
4. Click "Test Connection" to verify the settings
5. Click "OK" to save the connection

### Managing the Database

Once connected, you can:
- View and modify database tables
- Execute SQL queries
- Export and import data
- Manage users and privileges
- View server status

### Useful Queries

Here are some useful queries you can run in MySQL Workbench:

```sql
-- View all tables in the database
SHOW TABLES;

-- View all users
SELECT * FROM users;

-- View all transactions
SELECT * FROM transactions;

-- View all categories
SELECT * FROM categories;

-- View all budgets
SELECT * FROM budgets;
```

## API Documentation

Once the backend is running, you can access the interactive API documentation at:
- Swagger UI: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc

## Testing

### Backend Tests

Run the backend test suite:
```bash
docker-compose exec backend pytest
```

### Frontend Tests

Run the frontend test suite:
```bash
cd app/frontend
npm test
```

## Project Structure

```
expense-tracker/
├── app/
│   ├── backend/                 # FastAPI backend
│   │   ├── alembic/            # Database migrations
│   │   ├── app/                # Application code
│   │   │   ├── api/            # API endpoints
│   │   │   ├── core/           # Core functionality
│   │   │   ├── models/         # Database models
│   │   │   ├── schemas/        # Pydantic schemas
│   │   │   └── services/       # Business logic
│   │   ├── tests/              # Backend tests
│   │   ├── requirements.txt    # Python dependencies
│   │   └── main.py             # Application entry point
│   └── frontend/               # React frontend
│       ├── public/             # Static assets
│       ├── src/
│       │   ├── components/     # React components
│       │   ├── contexts/       # React contexts
│       │   ├── hooks/          # Custom hooks
│       │   ├── pages/          # Page components
│       │   ├── services/       # API services
│       │   ├── utils/          # Utility functions
│       │   ├── App.tsx         # Main app component
│       │   └── main.tsx        # Entry point
│       ├── package.json        # Node.js dependencies
│       └── vite.config.ts      # Vite configuration
├── scripts/                    # Utility scripts
│   ├── init.sql               # Database initialization script
│   └── seed_demo_data.py      # Demo data seeding script
├── .env.example               # Environment variables template
├── docker-compose.yml         # Docker Compose configuration
└── README.md                  # This file
```

## Environment Variables

The application uses the following environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | MySQL database connection string | `mysql+aiomysql://root:Root@123@127.0.0.1:3306/expense_tracker?charset=utf8mb4` |
| `SECRET_KEY` | Secret key for JWT encryption | Randomly generated |
| `ALGORITHM` | Algorithm for JWT encryption | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token expiration time in minutes | `30` |
| `FRONTEND_URL` | URL of the frontend application | `http://localhost:3000` |
| `VITE_API_URL` | URL of the backend API for frontend | `http://localhost:8001` |

## Database Configuration

The application is configured to use a local MySQL instance with the following settings:

- **Host**: 127.0.0.1
- **Port**: 3306
- **User**: root
- **Password**: Root@123
- **Database**: expense_tracker

Make sure your local MySQL instance is running and accessible with these credentials before starting the application.

## Docker Services

The application consists of two main Docker services:

- **backend**: The FastAPI backend service that handles API requests and database operations
- **frontend**: The React frontend service that serves the user interface

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.