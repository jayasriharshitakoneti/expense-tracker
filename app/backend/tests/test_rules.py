import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.models.rule import Rule
from app.models.category import Category


def test_create_rule(authorized_client, test_category):
    rule_data = {
        "name": "Food Rule",
        "description": "Categorize food expenses",
        "conditions": '{"description_contains": ["restaurant", "cafe", "food"]}',
        "actions": f'{{"category_id": {test_category.id}}}',
    }
    response = authorized_client.post("/api/rules/", json=rule_data)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == rule_data["name"]
    assert data["description"] == rule_data["description"]
    assert data["conditions"] == rule_data["conditions"]
    assert data["actions"] == rule_data["actions"]
    assert "id" in data


def test_create_rule_invalid_actions_category(authorized_client):
    rule_data = {
        "name": "Invalid Rule",
        "description": "Rule with invalid category",
        "conditions": '{"description_contains": ["test"]}',
        "actions": '{"category_id": 999}',  # Non-existent category
    }
    response = authorized_client.post("/api/rules/", json=rule_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_get_rules(authorized_client, test_rule):
    response = authorized_client.get("/api/rules/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == test_rule.id
    assert data[0]["name"] == test_rule.name
    assert data[0]["description"] == test_rule.description
    assert data[0]["conditions"] == test_rule.conditions
    assert data[0]["actions"] == test_rule.actions


def test_get_rule_by_id(authorized_client, test_rule):
    response = authorized_client.get(f"/api/rules/{test_rule.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == test_rule.id
    assert data["name"] == test_rule.name
    assert data["description"] == test_rule.description
    assert data["conditions"] == test_rule.conditions
    assert data["actions"] == test_rule.actions


def test_get_rule_not_found(authorized_client):
    response = authorized_client.get("/api/rules/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_rule(authorized_client, test_rule, test_category):
    updated_data = {
        "name": "Updated Food Rule",
        "description": "Updated description",
        "conditions": '{"description_contains": ["restaurant", "cafe", "food", "dining"]}',
        "actions": f'{{"category_id": {test_category.id}}}',
    }
    response = authorized_client.put(
        f"/api/rules/{test_rule.id}", json=updated_data
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == updated_data["name"]
    assert data["description"] == updated_data["description"]
    assert data["conditions"] == updated_data["conditions"]
    assert data["actions"] == updated_data["actions"]


def test_update_rule_not_found(authorized_client):
    updated_data = {
        "name": "Updated Rule",
        "description": "Updated description",
        "conditions": '{"description_contains": ["test"]}',
        "actions": '{"category_id": 1}',
    }
    response = authorized_client.put("/api/rules/999", json=updated_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_rule_invalid_actions_category(authorized_client, test_rule):
    updated_data = {
        "name": "Updated Rule",
        "description": "Updated description",
        "conditions": '{"description_contains": ["test"]}',
        "actions": '{"category_id": 999}',  # Non-existent category
    }
    response = authorized_client.put(f"/api/rules/{test_rule.id}", json=updated_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_rule(authorized_client, test_rule):
    response = authorized_client.delete(f"/api/rules/{test_rule.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify the rule is deleted
    get_response = authorized_client.get(f"/api/rules/{test_rule.id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_rule_not_found(authorized_client):
    response = authorized_client.delete("/api/rules/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_apply_rule(authorized_client, test_rule, test_category, db_session, test_user):
    # Create an uncategorized transaction
    from app.models.transaction import Transaction
    transaction = Transaction(
        amount=25.50,
        description="Lunch at a restaurant",
        date="2023-01-01",
        user_id=test_user.id,
    )
    db_session.add(transaction)
    db_session.commit()
    db_session.refresh(transaction)
    
    # Apply the rule
    response = authorized_client.post(f"/api/rules/{test_rule.id}/apply")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "message" in data
    assert "applied successfully" in data["message"]
    
    # Verify the transaction was categorized
    get_response = authorized_client.get(f"/api/transactions/{transaction.id}")
    transaction_data = get_response.json()
    assert transaction_data["category_id"] == test_category.id


def test_apply_rule_not_found(authorized_client):
    response = authorized_client.post("/api/rules/999/apply")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_apply_all_rules(authorized_client, test_rule, test_category, db_session, test_user):
    # Create multiple uncategorized transactions
    from app.models.transaction import Transaction
    transaction1 = Transaction(
        amount=25.50,
        description="Lunch at a restaurant",
        date="2023-01-01",
        user_id=test_user.id,
    )
    transaction2 = Transaction(
        amount=15.00,
        description="Coffee at a cafe",
        date="2023-01-02",
        user_id=test_user.id,
    )
    db_session.add(transaction1)
    db_session.add(transaction2)
    db_session.commit()
    
    # Apply all rules
    response = authorized_client.post("/api/rules/apply-all")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "message" in data
    assert "applied successfully" in data["message"]
    
    # Verify the transactions were categorized
    get_response1 = authorized_client.get(f"/api/transactions/{transaction1.id}")
    get_response2 = authorized_client.get(f"/api/transactions/{transaction2.id}")
    transaction1_data = get_response1.json()
    transaction2_data = get_response2.json()
    assert transaction1_data["category_id"] == test_category.id
    assert transaction2_data["category_id"] == test_category.id