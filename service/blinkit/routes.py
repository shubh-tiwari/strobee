from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from service.blinkit.parser import (
    parse_blinkit_sales_csv,
    parse_blinkit_ads_csv,
    build_blinkit_insight,
)
from service.blinkit.models import BlinkitInsight, BlinkitUploadResponse

router = APIRouter()


@router.post("/upload/sales", response_model=BlinkitUploadResponse)
async def upload_blinkit_sales(
    brand_id: str = Form(...),
    sales_file: UploadFile = File(...),
    ads_file: UploadFile | None = File(None),
):
    """
    Upload Blinkit sales CSV (and optionally ads CSV).
    Export from brands.blinkit.com → Reports → Download CSV.
    """
    try:
        sales_bytes = await sales_file.read()
        products, city_breakdown = parse_blinkit_sales_csv(sales_bytes)

        ads = []
        if ads_file:
            ads_bytes = await ads_file.read()
            ads = parse_blinkit_ads_csv(ads_bytes)

        insight = build_blinkit_insight(products, ads, city_breakdown)

        # TODO: store parsed_data in csv_uploads table (brand_id, platform='blinkit', filename, parsed_data)

        return BlinkitUploadResponse(
            status="ok",
            rows_parsed=len(products),
            insight=insight,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse Blinkit CSV: {e}")


@router.post("/upload/ads")
async def upload_blinkit_ads(
    brand_id: str = Form(...),
    file: UploadFile = File(...),
):
    """Upload just the Blinkit ads CSV separately."""
    try:
        ads_bytes = await file.read()
        ads = parse_blinkit_ads_csv(ads_bytes)
        total_spend = sum(a.spend for a in ads)
        total_revenue = sum(a.revenue for a in ads)

        return {
            "status": "ok",
            "campaigns_parsed": len(ads),
            "total_spend": round(total_spend, 2),
            "total_revenue": round(total_revenue, 2),
            "blended_roas": round(total_revenue / total_spend, 2) if total_spend > 0 else 0,
            "campaigns": [a.model_dump() for a in ads],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse Blinkit ads CSV: {e}")
