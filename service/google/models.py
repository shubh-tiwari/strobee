from pydantic import BaseModel
from typing import Optional


class GoogleOAuthRequest(BaseModel):
    code: str
    redirect_uri: str


class GoogleTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str


class GoogleCampaignMetric(BaseModel):
    campaign_id: str
    campaign_name: str
    status: str
    spend: float  # in INR (converted from micros)
    impressions: int
    clicks: int
    ctr: float
    conversions: float
    conversions_value: float
    cost_per_conversion: float
    roas: float


class GoogleKeywordMetric(BaseModel):
    keyword: str
    match_type: str
    campaign_name: str
    ad_group_name: str
    impressions: int
    clicks: int
    spend: float
    conversions: float
    quality_score: Optional[int] = None


class GoogleAccountInsight(BaseModel):
    total_spend: float
    total_impressions: int
    total_clicks: int
    total_conversions: float
    total_conversions_value: float
    blended_roas: float
    blended_ctr: float
    campaigns: list[GoogleCampaignMetric]


class GoogleConnectRequest(BaseModel):
    brand_id: str
    code: str
    redirect_uri: str
    customer_id: str
