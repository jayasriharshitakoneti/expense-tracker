import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.models.category import Category


def test_get_spending_by_category(authorized_client, test_transaction, test_category):
    response = authorized_client.get("/api/analytics/spending-by-category")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_category.id
    assert data[0]["category_name"] == test_category.name
    assert data[0]["total_amount"] == test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_spending_by_category_with_date_range(authorized_client, test_transaction, test_category):
    response = authorized_client.get(
        "/api/analytics/spending-by-category?start_date=2023-01-01&end_date=2023-01-31"
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_category.id
    assert data[0]["category_name"] == test_category.name
    assert data[0]["total_amount"] == test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_spending_by_category_empty_date_range(authorized_client, test_transaction, test_category):
    response = authorized_client.get(
        "/api/analytics/spending-by-category?start_date=2023-02-01&end_date=2023-02-28"
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 0


def test_get_spending_over_time(authorized_client, test_transaction):
    response = authorized_client.get("/api/analytics/spending-over-time")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["date"] == test_transaction.date
    assert data[0]["total_amount"] == test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_spending_over_time_with_grouping(authorized_client, test_transaction):
    response = authorized_client.get("/api/analytics/spending-over-time?group_by=month")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["date"] == "2023-01"  # Month format
    assert data[0]["total_amount"] == test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_spending_over_time_with_date_range(authorized_client, test_transaction):
    response = authorized_client.get(
        "/api/analytics/spending-over-time?start_date=2023-01-01&end_date=2023-01-31"
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["date"] == test_transaction.date
    assert data[0]["total_amount"] == test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_budget_vs_actual(authorized_client, test_budget, test_transaction):
    response = authorized_client.get("/api/analytics/budget-vs-actual")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_budget.category_id
    assert data[0]["budget_amount"] == test_budget.amount
    assert data[0]["actual_amount"] == test_transaction.amount
    assert data[0]["difference"] == test_budget.amount - test_transaction.amount
    assert data[0]["percentage"] == (test_transaction.amount / test_budget.amount) * 100


def test_get_budget_vs_actual_with_period(authorized_client, test_budget, test_transaction):
    response = authorized_client.get("/api/analytics/budget-vs-actual?period=monthly")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_budget.category_id
    assert data[0]["budget_amount"] == test_budget.amount
    assert data[0]["actual_amount"] == test_transaction.amount
    assert data[0]["difference"] == test_budget.amount - test_transaction.amount
    assert data[0]["percentage"] == (test_transaction.amount / test_budget.amount) * 100


def test_get_budget_vs_actual_empty(authorized_client, db_session, test_user, test_category):
    # Create a budget but no transactions
    from app.models.budget import Budget
    budget = Budget(
        amount=500.00,
        period="monthly",
        category_id=test_category.id,
        user_id=test_user.id,
    )
    db_session.add(budget)
    db_session.commit()
    
    response = authorized_client.get("/api/analytics/budget-vs-actual")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == budget.category_id
    assert data[0]["budget_amount"] == budget.amount
    assert data[0]["actual_amount"] == 0
    assert data[0]["difference"] == budget.amount
    assert data[0]["percentage"] == 0


def test_get_monthly_summary(authorized_client, test_transaction):
    response = authorized_client.get("/api/analytics/monthly-summary")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["month"] == "2023-01"
    assert data[0]["total_income"] == 0
    assert data[0]["total_expenses"] == test_transaction.amount
    assert data[0]["net"] == -test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_monthly_summary_with_year(authorized_client, test_transaction):
    response = authorized_client.get("/api/analytics/monthly-summary?year=2023")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["month"] == "2023-01"
    assert data[0]["total_income"] == 0
    assert data[0]["total_expenses"] == test_transaction.amount
    assert data[0]["net"] == -test_transaction.amount
    assert data[0]["transaction_count"] == 1


def test_get_monthly_summary_empty_year(authorized_client, test_transaction):
    response = authorized_client.get("/api/analytics/monthly-summary?year=2024")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 0


def test_get_category_trends(authorized_client, test_transaction, test_category):
    response = authorized_client.get("/api/analytics/category-trends")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_category.id
    assert data[0]["category_name"] == test_category.name
    assert len(data[0]["monthly_data"]) == 1
    assert data[0]["monthly_data"][0]["month"] == "2023-01"
    assert data[0]["monthly_data"][0]["amount"] == test_transaction.amount


def test_get_category_trends_with_year(authorized_client, test_transaction, test_category):
    response = authorized_client.get("/api/analytics/category-trends?year=2023")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_category.id
    assert data[0]["category_name"] == test_category.name
    assert len(data[0]["monthly_data"]) == 1
    assert data[0]["monthly_data"][0]["month"] == "2023-01"
    assert data[0]["monthly_data"][0]["amount"] == test_transaction.amount


def test_get_category_trends_empty_year(authorized_client, test_transaction, test_category):
    response = authorized_client.get("/api/analytics/category-trends?year=2024")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["category_id"] == test_category.id
    assert data[0]["category_name"] == test_category.name
    assert len(data[0]["monthly_data"]) == 0