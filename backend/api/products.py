"""
Products API — Stage 1: Product Registration & Spec Configuration
Configures product specifications, GSM, tolerances, and defect categories once.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from core.database import get_db
from core.models import Product

router = APIRouter(prefix="/products", tags=["Products"])


class ProductCreate(BaseModel):
    name: str = Field(..., example="Cotton Fabric 220 GSM")
    category: str = Field(default="textile", example="textile")
    spec_version: str = Field(default="v1.3", example="v1.3")
    gsm: int = Field(default=220, example=220)
    defect_categories: List[str] = Field(
        default=["holes", "stains", "broken_threads", "weave_anomaly"],
        example=["holes", "stains", "broken_threads", "weave_anomaly"]
    )
    description: Optional[str] = Field(
        default="Plain weave bleached cotton sheeting for garment export",
        example="Plain weave bleached cotton sheeting for garment export"
    )


class ProductOut(BaseModel):
    id: str
    name: str
    category: str
    spec_version: str
    gsm: int
    defect_categories: List[str]
    description: Optional[str]
    is_active: bool
    created_at: Any

    class Config:
        from_attributes = True


@router.get("/", response_model=List[ProductOut])
def list_products(db: Session = Depends(get_db)):
    """List all registered products and their inspection specifications."""
    return db.query(Product).filter(Product.is_active == True).all()


@router.post("/", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    """Stage 1: Register new product specification (configured once per line)."""
    product = Product(
        name=payload.name,
        category=payload.category,
        spec_version=payload.spec_version,
        gsm=payload.gsm,
        defect_categories=payload.defect_categories,
        description=payload.description
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: str, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
