import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.models.category import Category


def test_create_transaction(authorized_client, test_category):
    transaction_data = {
        "amount": 25.50,
        "description": "Lunch",
        "date": "2023-01-01",
        "category_id": test_category.id,
    }
    response = authorized_client.post("/api/transactions/", json=transaction_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["amount"] == transaction_data["amount"]
    assert data["description"] == transaction_data["description"]
    assert data["date"] == transaction_data["date"]
    assert data["category_id"] == transaction_data["category_id"]
    assert "id" in data


def test_create_transaction_invalid_category(authorized_client):
    transaction_data = {
        "amount": 25.50,
        "description": "Lunch",
        "date": "2023-01-01",
        "category_id": 999,  # Non-existent category
    }
    response = authorized_client.post("/api/transactions/", json=transaction_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_transactions(authorized_client, test_transaction):
    response = authorized_client.get("/api/transactions/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_transaction.id
    assert data[0]["amount"] == test_transaction.amount
    assert data[0]["description"] == test_transaction.description


def test_get_transaction_by_id(authorized_client, test_transaction):
    response = authorized_client.get(f"/api/transactions/{test_transaction.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == test_transaction.id
    assert data["amount"] == test_transaction.amount
    assert data["description"] == test_transaction.description


def test_get_transaction_not_found(authorized_client):
    response = authorized_client.get("/api/transactions/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_transaction(authorized_client, test_transaction):
    updated_data = {
        "amount": 30.00,
        "description": "Updated Lunch",
        "date": "2023-01-02",
        "category_id": test_transaction.category_id,
    }
    response = authorized_client.put(
        f"/api/transactions/{test_transaction.id}", json=updated_data
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["amount"] == updated_data["amount"]
    assert data["description"] == updated_data["description"]
    assert data["date"] == updated_data["date"]


def test_update_transaction_not_found(authorized_client):
    updated_data = {
        "amount": 30.00,
        "description": "Updated Lunch",
        "date": "2023-01-02",
        "category_id": 1,
    }
    response = authorized_client.put("/api/transactions/999", json=updated_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_transaction(authorized_client, test_transaction):
    response = authorized_client.delete(f"/api/transactions/{test_transaction.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify the transaction is deleted
    get_response = authorized_client.get(f"/api/transactions/{test_transaction.id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_transaction_not_found(authorized_client):
    response = authorized_client.delete("/api/transactions/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_transactions_by_category(authorized_client, test_transaction, test_category):
    response = authorized_client.get(f"/api/transactions/?category_id={test_category.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_transaction.id
    assert data[0]["category_id"] == test_category.id


def test_get_transactions_by_date_range(authorized_client, test_transaction):
    response = authorized_client.get("/api/transactions/?start_date=2023-01-01&end_date=2023-01-31")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_transaction.id


def test_get_transactions_by_amount_range(authorized_client, test_transaction):
    response = authorized_client.get("/api/transactions/?min_amount=20&max_amount=30")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_transaction.id


def test_upload_transactions_csv(authorized_client):
    csv_content = """Date,Description,Amount,Category
2023-01-01,Grocery Store,50.25,Food
2023-01-02,Gas Station,35.00,Transportation
"""
    files = {"file": ("transactions.csv", csv_content, "text/csv")}
    response = authorized_client.post("/api/transactions/upload", files=files)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "message" in data
    assert "imported" in data["message"]


def test_upload_transactions_invalid_format(authorized_client):
    invalid_content = "This is not a valid CSV file"
    files = {"file": ("invalid.txt", invalid_content, "text/plain")}
    response = authorized_client.post("/api/transactions/upload", files=files)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_upload_transactions_no_file(authorized_client):
    response = authorized_client.post("/api/transactions/upload")
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY