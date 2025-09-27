import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import Category


def test_create_budget(authorized_client, test_category):
    budget_data = {
        "amount": 500.00,
        "period": "monthly",
        "category_id": test_category.id,
    }
    response = authorized_client.post("/api/budgets/", json=budget_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["amount"] == budget_data["amount"]
    assert data["period"] == budget_data["period"]
    assert data["category_id"] == budget_data["category_id"]
    assert "id" in data


def test_create_budget_invalid_category(authorized_client):
    budget_data = {
        "amount": 500.00,
        "period": "monthly",
        "category_id": 999,  # Non-existent category
    }
    response = authorized_client.post("/api/budgets/", json=budget_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_create_budget_duplicate_category(authorized_client, test_budget):
    budget_data = {
        "amount": 600.00,  # Different amount
        "period": "monthly",
        "category_id": test_budget.category_id,  # Same category
    }
    response = authorized_client.post("/api/budgets/", json=budget_data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Budget already exists for this category" in response.json()["detail"]


def test_get_budgets(authorized_client, test_budget):
    response = authorized_client.get("/api/budgets/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_budget.id
    assert data[0]["amount"] == test_budget.amount
    assert data[0]["period"] == test_budget.period
    assert data[0]["category_id"] == test_budget.category_id


def test_get_budget_by_id(authorized_client, test_budget):
    response = authorized_client.get(f"/api/budgets/{test_budget.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == test_budget.id
    assert data["amount"] == test_budget.amount
    assert data["period"] == test_budget.period
    assert data["category_id"] == test_budget.category_id


def test_get_budget_not_found(authorized_client):
    response = authorized_client.get("/api/budgets/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_budget(authorized_client, test_budget):
    updated_data = {
        "amount": 600.00,
        "period": "weekly",
        "category_id": test_budget.category_id,
    }
    response = authorized_client.put(
        f"/api/budgets/{test_budget.id}", json=updated_data
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["amount"] == updated_data["amount"]
    assert data["period"] == updated_data["period"]


def test_update_budget_not_found(authorized_client):
    updated_data = {
        "amount": 600.00,
        "period": "weekly",
        "category_id": 1,
    }
    response = authorized_client.put("/api/budgets/999", json=updated_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_budget_duplicate_category(authorized_client, db_session, test_user, test_category):
    # Create two categories
    category1 = Category(
        name="Food",
        description="Food and dining expenses",
        user_id=test_user.id,
    )
    category2 = Category(
        name="Transportation",
        description="Transportation expenses",
        user_id=test_user.id,
    )
    db_session.add(category1)
    db_session.add(category2)
    db_session.commit()
    
    # Create budgets for both categories
    budget1 = Budget(
        amount=500.00,
        period="monthly",
        category_id=category1.id,
        user_id=test_user.id,
    )
    budget2 = Budget(
        amount=300.00,
        period="monthly",
        category_id=category2.id,
        user_id=test_user.id,
    )
    db_session.add(budget1)
    db_session.add(budget2)
    db_session.commit()
    
    # Try to update budget2 with the same category as budget1
    updated_data = {
        "amount": 400.00,
        "period": "monthly",
        "category_id": category1.id,
    }
    response = authorized_client.put(f"/api/budgets/{budget2.id}", json=updated_data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Budget already exists for this category" in response.json()["detail"]


def test_delete_budget(authorized_client, test_budget):
    response = authorized_client.delete(f"/api/budgets/{test_budget.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify the budget is deleted
    get_response = authorized_client.get(f"/api/budgets/{test_budget.id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_budget_not_found(authorized_client):
    response = authorized_client.delete("/api/budgets/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_budget_status(authorized_client, test_budget, test_transaction):
    response = authorized_client.get(f"/api/budgets/{test_budget.id}/status")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "budget" in data
    assert "spent" in data
    assert "remaining" in data
    assert "percentage" in data
    assert data["budget"] == test_budget.amount
    assert data["spent"] == test_transaction.amount
    assert data["remaining"] == test_budget.amount - test_transaction.amount
    assert data["percentage"] == (test_transaction.amount / test_budget.amount) * 100


def test_get_budget_status_not_found(authorized_client):
    response = authorized_client.get("/api/budgets/999/status")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_all_budgets_status(authorized_client, test_budget, test_transaction):
    response = authorized_client.get("/api/budgets/status")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["budget_id"] == test_budget.id
    assert data[0]["budget"] == test_budget.amount
    assert data[0]["spent"] == test_transaction.amount
    assert data[0]["remaining"] == test_budget.amount - test_transaction.amount
    assert data[0]["percentage"] == (test_transaction.amount / test_budget.amount) * 100