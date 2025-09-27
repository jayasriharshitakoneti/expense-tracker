import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.models.category import Category


def test_create_category(authorized_client):
    category_data = {
        "name": "Food",
        "description": "Food and dining expenses",
    }
    response = authorized_client.post("/api/categories/", json=category_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == category_data["name"]
    assert data["description"] == category_data["description"]
    assert "id" in data


def test_create_category_duplicate_name(authorized_client, test_category):
    category_data = {
        "name": test_category.name,
        "description": "Different description",
    }
    response = authorized_client.post("/api/categories/", json=category_data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Category with this name already exists" in response.json()["detail"]


def test_get_categories(authorized_client, test_category):
    response = authorized_client.get("/api/categories/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_category.id
    assert data[0]["name"] == test_category.name
    assert data[0]["description"] == test_category.description


def test_get_category_by_id(authorized_client, test_category):
    response = authorized_client.get(f"/api/categories/{test_category.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == test_category.id
    assert data["name"] == test_category.name
    assert data["description"] == test_category.description


def test_get_category_not_found(authorized_client):
    response = authorized_client.get("/api/categories/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_category(authorized_client, test_category):
    updated_data = {
        "name": "Updated Food",
        "description": "Updated description",
    }
    response = authorized_client.put(
        f"/api/categories/{test_category.id}", json=updated_data
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == updated_data["name"]
    assert data["description"] == updated_data["description"]


def test_update_category_not_found(authorized_client):
    updated_data = {
        "name": "Updated Food",
        "description": "Updated description",
    }
    response = authorized_client.put("/api/categories/999", json=updated_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_category_duplicate_name(authorized_client, db_session, test_user):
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
    
    # Try to update category2 with the same name as category1
    updated_data = {
        "name": "Food",
        "description": "Updated description",
    }
    response = authorized_client.put(f"/api/categories/{category2.id}", json=updated_data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Category with this name already exists" in response.json()["detail"]


def test_delete_category(authorized_client, test_category):
    response = authorized_client.delete(f"/api/categories/{test_category.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify the category is deleted
    get_response = authorized_client.get(f"/api/categories/{test_category.id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_category_not_found(authorized_client):
    response = authorized_client.delete("/api/categories/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_category_with_transactions(authorized_client, db_session, test_user, test_category):
    # Create a transaction with the category
    from app.models.transaction import Transaction
    transaction = Transaction(
        amount=25.50,
        description="Lunch",
        date="2023-01-01",
        category_id=test_category.id,
        user_id=test_user.id,
    )
    db_session.add(transaction)
    db_session.commit()
    
    # Try to delete the category
    response = authorized_client.delete(f"/api/categories/{test_category.id}")
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Cannot delete category with associated transactions" in response.json()["detail"]