"""Initial tables

Revision ID: 001
Revises: 
Create Date: 2023-11-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql
from sqlalchemy import Uuid

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', Uuid(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()'), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )
    
    # Create rules table
    op.create_table(
        'rules',
        sa.Column('id', Uuid(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()'), nullable=True),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('match_type', mysql.ENUM('CONTAINS', 'REGEX', 'EQUALS', 'STARTS_WITH', 'ENDS_WITH'), nullable=False),
        sa.Column('pattern', sa.String(length=255), nullable=False),
        sa.Column('set_category', sa.String(length=60), nullable=True),
        sa.Column('set_subcategory', sa.String(length=60), nullable=True),
        sa.Column('set_merchant', sa.String(length=120), nullable=True),
        sa.Column('set_sign', mysql.ENUM('EXPENSE', 'INCOME'), nullable=True),
        sa.Column('add_tags', mysql.JSON, nullable=True),
        sa.Column('priority', sa.Integer(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create statement_files table
    op.create_table(
        'statement_files',
        sa.Column('id', Uuid(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()'), nullable=True),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('original_name', sa.String(length=255), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('stored_path', sa.String(length=255), nullable=False),
        sa.Column('parse_status', mysql.ENUM('PENDING', 'PARSED', 'FAILED'), nullable=False),
        sa.Column('log', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create budgets table
    op.create_table(
        'budgets',
        sa.Column('id', Uuid(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()'), nullable=True),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('category', sa.String(length=60), nullable=False),
        sa.Column('month', sa.String(length=7), nullable=False),
        sa.Column('amount_limit', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'category', 'month', name='unique_user_category_month')
    )
    
    # Create transactions table
    op.create_table(
        'transactions',
        sa.Column('id', Uuid(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()'), nullable=True),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('account_name', sa.String(length=100), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('posted_date', sa.Date(), nullable=True),
        sa.Column('raw_description', sa.Text(), nullable=False),
        sa.Column('normalized_merchant', sa.String(length=120), nullable=False),
        sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('category', sa.String(length=60), nullable=False),
        sa.Column('subcategory', sa.String(length=60), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('tags', mysql.JSON, nullable=True),
        sa.Column('source_file_id', sa.String(length=36), nullable=True),
        sa.Column('hash', sa.String(length=64), nullable=False),
        sa.Column('is_recurring', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['source_file_id'], ['statement_files.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('hash'),
        sa.Index('idx_user_date', 'user_id', 'date'),
        sa.Index('idx_user_category_date', 'user_id', 'category', 'date'),
        sa.Index('idx_user_merchant_date', 'user_id', 'normalized_merchant', 'date')
    )


def downgrade() -> None:
    # Drop transactions table
    op.drop_table('transactions')
    
    # Drop budgets table
    op.drop_table('budgets')
    
    # Drop statement_files table
    op.drop_table('statement_files')
    
    # Drop rules table
    op.drop_table('rules')
    
    # Drop users table
    op.drop_table('users')