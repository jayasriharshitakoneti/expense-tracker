import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.core.auth import create_access_token
from app.models.user import User
from app.models.transaction import Transaction
from app.models.category import Category
from app.models.budget import Budget
from app.models.rule import Rule

# Use an in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def test_user(db_session):
    user = User(
        email="test@example.com",
        first_name="Test",
        last_name="User",
        hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # "password"
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_user_token(test_user):
    access_token = create_access_token(data={"sub": test_user.email})
    return access_token


@pytest.fixture(scope="function")
def authorized_client(client, test_user_token):
    client.headers = {"Authorization": f"Bearer {test_user_token}"}
    return client


@pytest.fixture(scope="function")
def test_category(db_session, test_user):
    category = Category(
        name="Food",
        description="Food and dining expenses",
        user_id=test_user.id,
    )
    db_session.add(category)
    db_session.commit()
    db_session.refresh(category)
    return category


@pytest.fixture(scope="function")
def test_transaction(db_session, test_user, test_category):
    transaction = Transaction(
        amount=25.50,
        description="Lunch",
        date="2023-01-01",
        category_id=test_category.id,
        user_id=test_user.id,
    )
    db_session.add(transaction)
    db_session.commit()
    db_session.refresh(transaction)
    return transaction


@pytest.fixture(scope="function")
def test_budget(db_session, test_user, test_category):
    budget = Budget(
        amount=500.00,
        period="monthly",
        category_id=test_category.id,
        user_id=test_user.id,
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    return budget


@pytest.fixture(scope="function")
def test_rule(db_session, test_user, test_category):
    rule = Rule(
        name="Food Rule",
        description="Categorize food expenses",
        conditions='{"description_contains": ["restaurant", "cafe", "food"]}',
        actions=f'{{"category_id": {test_category.id}}}',
        user_id=test_user.id,
    )
    db_session.add(rule)
    db_session.commit()
    db_session.refresh(rule)
    return rule