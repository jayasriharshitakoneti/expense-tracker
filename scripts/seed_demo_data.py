#!/usr/bin/env python3

import sys
import os
import random
from datetime import datetime, timedelta
from decimal import Decimal

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

from backend.core.database import SessionLocal, engine
from backend.models.base import Base
from backend.models.user import User
from backend.models.category import Category
from backend.models.transaction import Transaction
from backend.models.budget import Budget
from backend.models.rule import Rule

# Create tables
Base.metadata.create_all(bind=engine)

# Sample data
CATEGORIES = [
    {"name": "Food & Dining", "description": "Restaurants, groceries, food delivery"},
    {"name": "Transportation", "description": "Gas, public transit, ride-sharing"},
    {"name": "Shopping", "description": "Clothing, electronics, online shopping"},
    {"name": "Entertainment", "description": "Movies, concerts, streaming services"},
    {"name": "Bills & Utilities", "description": "Electricity, water, internet, phone"},
    {"name": "Healthcare", "description": "Doctor visits, medications, insurance"},
    {"name": "Education", "description": "Tuition, books, courses"},
    {"name": "Travel", "description": "Flights, hotels, vacations"},
    {"name": "Personal Care", "description": "Haircuts, spa, cosmetics"},
    {"name": "Income", "description": "Salary, freelance work, investments"},
]

TRANSACTION_DESCRIPTIONS = [
    "Grocery Store",
    "Restaurant",
    "Gas Station",
    "Online Shopping",
    "Movie Theater",
    "Coffee Shop",
    "Electric Bill",
    "Doctor Visit",
    "Bookstore",
    "Flight Booking",
    "Salary Deposit",
    "Freelance Work",
    "Investment Return",
    "Rent Payment",
    "Gym Membership",
    "Streaming Service",
    "Pharmacy",
    "Hair Salon",
    "Taxi Ride",
    "Clothing Store",
]

BUDGET_PERIODS = ["weekly", "monthly", "yearly"]

RULE_CONDITIONS = [
    '{"description_contains": ["restaurant", "cafe", "food", "dining"]}',
    '{"description_contains": ["gas", "fuel", "shell", "bp"]}',
    '{"description_contains": ["amazon", "ebay", "walmart", "target"]}',
    '{"description_contains": ["netflix", "hulu", "spotify", "disney+"]}',
    '{"description_contains": ["electric", "water", "internet", "phone"]}',
]

def create_demo_user(db):
    """Create a demo user"""
    user = User(
        email="demo@example.com",
        first_name="Demo",
        last_name="User",
        hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "password"
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def create_categories(db, user):
    """Create categories for the user"""
    categories = []
    for cat_data in CATEGORIES:
        category = Category(
            name=cat_data["name"],
            description=cat_data["description"],
            user_id=user.id,
        )
        db.add(category)
        categories.append(category)
    
    db.commit()
    for category in categories:
        db.refresh(category)
    
    return categories

def create_transactions(db, user, categories, count=50):
    """Create random transactions for the user"""
    transactions = []
    
    # Generate dates for the past year
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    for _ in range(count):
        # Random date within the past year
        random_days = random.randint(0, 365)
        transaction_date = start_date + timedelta(days=random_days)
        
        # Random category
        category = random.choice(categories)
        
        # Random description
        description = random.choice(TRANSACTION_DESCRIPTIONS)
        
        # Random amount
        if category.name == "Income":
            amount = Decimal(random.uniform(1000, 5000)).quantize(Decimal('0.01'))
        else:
            amount = Decimal(random.uniform(5, 200)).quantize(Decimal('0.01'))
        
        transaction = Transaction(
            amount=amount,
            description=description,
            date=transaction_date.strftime("%Y-%m-%d"),
            category_id=category.id,
            user_id=user.id,
        )
        db.add(transaction)
        transactions.append(transaction)
    
    db.commit()
    for transaction in transactions:
        db.refresh(transaction)
    
    return transactions

def create_budgets(db, user, categories):
    """Create budgets for expense categories"""
    budgets = []
    
    for category in categories:
        # Skip income category for budgets
        if category.name == "Income":
            continue
        
        # Random budget amount based on category
        if category.name in ["Food & Dining", "Transportation"]:
            budget_amount = Decimal(random.uniform(300, 600)).quantize(Decimal('0.01'))
        elif category.name in ["Bills & Utilities", "Shopping"]:
            budget_amount = Decimal(random.uniform(500, 1000)).quantize(Decimal('0.01'))
        else:
            budget_amount = Decimal(random.uniform(100, 400)).quantize(Decimal('0.01'))
        
        # Random period (mostly monthly)
        period_weights = [0.1, 0.85, 0.05]  # weekly, monthly, yearly
        period = random.choices(BUDGET_PERIODS, weights=period_weights)[0]
        
        budget = Budget(
            amount=budget_amount,
            period=period,
            category_id=category.id,
            user_id=user.id,
        )
        db.add(budget)
        budgets.append(budget)
    
    db.commit()
    for budget in budgets:
        db.refresh(budget)
    
    return budgets

def create_rules(db, user, categories):
    """Create categorization rules"""
    rules = []
    
    # Create rules for the first 5 categories
    for i in range(min(5, len(categories))):
        category = categories[i]
        
        # Skip income category for rules
        if category.name == "Income":
            continue
        
        rule = Rule(
            name=f"{category.name} Categorization Rule",
            description=f"Automatically categorize {category.name.lower()} expenses",
            conditions=RULE_CONDITIONS[i],
            actions=f'{{"category_id": {category.id}}}',
            user_id=user.id,
        )
        db.add(rule)
        rules.append(rule)
    
    db.commit()
    for rule in rules:
        db.refresh(rule)
    
    return rules

def main():
    """Main function to seed demo data"""
    db = SessionLocal()
    
    try:
        print("Creating demo user...")
        user = create_demo_user(db)
        
        print("Creating categories...")
        categories = create_categories(db, user)
        
        print("Creating transactions...")
        transactions = create_transactions(db, user, categories, count=100)
        
        print("Creating budgets...")
        budgets = create_budgets(db, user, categories)
        
        print("Creating rules...")
        rules = create_rules(db, user, categories)
        
        print("\nDemo data created successfully!")
        print(f"User: {user.first_name} {user.last_name} ({user.email})")
        print(f"Password: password")
        print(f"Categories: {len(categories)}")
        print(f"Transactions: {len(transactions)}")
        print(f"Budgets: {len(budgets)}")
        print(f"Rules: {len(rules)}")
        
    except Exception as e:
        print(f"Error creating demo data: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()