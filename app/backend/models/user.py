from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from passlib.context import CryptContext
from .base import BaseModel
import uuid

# Password context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class User(BaseModel):
    """
    User model for authentication and user management
    """
    __tablename__ = "users"
    
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    verification_token = Column(CHAR(36), nullable=True, unique=True)
    reset_password_token = Column(CHAR(36), nullable=True, unique=True)
    reset_password_expires = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    transactions = relationship("Transaction", back_populates="user")
    statement_files = relationship("StatementFile", back_populates="user")
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.verification_token:
            self.verification_token = str(uuid.uuid4())
    
    def set_password(self, password: str):
        """Set hashed password"""
        self.hashed_password = pwd_context.hash(password)
    
    def check_password(self, password: str) -> bool:
        """Check if password matches"""
        return pwd_context.verify(password, self.hashed_password)
    
    def generate_verification_token(self) -> str:
        """Generate a new verification token"""
        self.verification_token = str(uuid.uuid4())
        return self.verification_token
    
    def generate_reset_password_token(self) -> str:
        """Generate a new password reset token"""
        self.reset_password_token = str(uuid.uuid4())
        # Set expiration to 1 hour from now
        from datetime import datetime, timedelta
        self.reset_password_expires = datetime.utcnow() + timedelta(hours=1)
        return self.reset_password_token
    
    def is_reset_token_valid(self) -> bool:
        """Check if reset token is still valid"""
        if not self.reset_password_expires:
            return False
        from datetime import datetime
        return datetime.utcnow() < self.reset_password_expires
    
    def __repr__(self):
        return f"<User {self.username}>"