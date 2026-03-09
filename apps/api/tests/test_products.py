"""Product endpoint tests."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product


@pytest.mark.asyncio
async def test_list_products_empty(client: AsyncClient, auth_headers: dict):
    response = await client.get("/api/products", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_list_products_unauthenticated(client: AsyncClient):
    response = await client.get("/api/products")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_product_not_found(client: AsyncClient, auth_headers: dict):
    response = await client.get("/api/products/999", headers=auth_headers)
    assert response.status_code == 404
