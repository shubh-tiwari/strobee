from pydantic import BaseModel
from typing import Optional


class MetaTokenExchangeRequest(BaseModel):
    short_lived_token: str


class MetaTokenExchangeResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class MetaAdAccount(BaseModel):
    account_id: str
    name: str
    currency: str
    account_status: int


class MetaCampaignInsight(BaseModel):
    campaign_id: str
    campaign_name: str
    status: str
    spend: float
    impressions: int
    clicks: int
    ctr: float
    cpc: float
    cpm: float
    purchases: int
    purchase_value: float
    roas: float


class MetaAccountInsight(BaseModel):
    spend: float
    impressions: int
    clicks: int
    ctr: float
    cpc: float
    cpm: float
    total_purchases: int
    total_purchase_value: float
    blended_roas: float
    campaigns: list[MetaCampaignInsight]


class MetaConnectRequest(BaseModel):
    brand_id: str
    short_lived_token: str
    account_id: str
