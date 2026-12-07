"""Main entry point tests"""
import pytest
import asyncio
from app.database.engine import init_db, close_db


async def test_init_db():
    """Database init should work without errors"""
    await init_db()
    await close_db()


async def test_init_db_idempotent():
    """Init DB should be idempotent (can run multiple times)"""
    await init_db()
    await init_db()  # Should not raise
    await close_db()