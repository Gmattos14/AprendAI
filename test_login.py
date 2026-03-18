"""Test login directly against database."""

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select

from app.core.config import settings
from app.core.security import verify_password
from app.db.models.user import User


async def test_login():
    """Test if stored password can be verified."""
    
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # Get demo user
        result = await session.execute(
            select(User).where(User.email == "demo@educai.com")
        )
        user = result.scalar_one_or_none()
        
        if not user:
            print("❌ User not found in database")
            return
        
        print(f"✅ User found: {user.email}")
        print(f"   Stored hash: {user.hashed_password}")
        print(f"   is_active: {user.is_active}")
        
        # Test password
        test_pass = "Demo123!"
        result = verify_password(test_pass, user.hashed_password)
        print(f"   Password 'Demo123!' matches: {result}")
        
        if not result:
            print("\n❌ PASSWORD DOES NOT MATCH - Try resetting it")
        else:
            print("\n✅ Login should work")
    
    await engine.dispose()


if __name__ == "__main__":
    # Change to backend directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent / "backend"))
    
    asyncio.run(test_login())
