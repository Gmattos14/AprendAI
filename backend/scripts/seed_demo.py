"""Script para criar conta demo no banco de dados."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.models.school import School
from app.db.models.user import User, UserRole


async def seed_demo():
    """Create demo user and school."""
    
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        # Check if demo school already exists
        result = await session.execute(
            select(School).where(School.slug == "demo-school")
        )
        school = result.scalar_one_or_none()
        
        if not school:
            print("✓ Criando escola demo...")
            school = School(
                name="Escola Demo",
                slug="demo-school"
            )
            session.add(school)
            await session.flush()
        else:
            print("✓ Escola demo já existe")
        
        # Check if demo user already exists
        result = await session.execute(
            select(User).where(User.email == "demo@educai.com")
        )
        user = result.scalar_one_or_none()
        
        if not user:
            print("✓ Criando usuário demo...")
            user = User(
                school_id=school.id,
                email="demo@educai.com",
                hashed_password=hash_password("Demo123!"),
                full_name="Professor Demo",
                role=UserRole.PROFESSOR,
                is_active=True
            )
            session.add(user)
        else:
            print("✓ Usuário demo já existe")
        
        # Check if coordenador demo exists
        result = await session.execute(
            select(User).where(User.email == "admin@educai.com")
        )
        admin = result.scalar_one_or_none()
        
        if not admin:
            print("✓ Criando coordenador demo...")
            admin = User(
                school_id=school.id,
                email="admin@educai.com",
                hashed_password=hash_password("Admin123!"),
                full_name="Coordenador Demo",
                role=UserRole.COORDENADOR,
                is_active=True
            )
            session.add(admin)
        else:
            print("✓ Coordenador demo já existe")
        
        await session.commit()
        print("\n✓ Conta demo criada com sucesso!\n")
        print("=" * 50)
        print("CREDENCIAIS DEMO:")
        print("=" * 50)
        print("Professor:")
        print("  Email:    demo@educai.com")
        print("  Senha:    Demo123!")
        print("\nCoordenador:")
        print("  Email:    admin@educai.com")
        print("  Senha:    Admin123!")
        print("=" * 50)
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_demo())
