import httpx
from typing import Optional
from service.config import get_settings
from service.meta.models import (
    MetaTokenExchangeResponse,
    MetaAdAccount,
    MetaCampaignInsight,
    MetaAccountInsight,
)

BASE_URL = "https://graph.facebook.com/v21.0"


class MetaAdsClient:
    """Client for Meta (Facebook) Marketing API."""

    def __init__(self, access_token: str):
        self.access_token = access_token
        self._client = httpx.AsyncClient(
            timeout=30,
            headers={"Authorization": f"Bearer {access_token}"},
        )

    async def close(self):
        await self._client.aclose()

    @staticmethod
    async def exchange_token(short_lived_token: str) -> MetaTokenExchangeResponse:
        """Exchange a short-lived token for a 60-day long-lived token."""
        settings = get_settings()
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{BASE_URL}/oauth/access_token",
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": settings.meta_app_id,
                    "client_secret": settings.meta_app_secret,
                    "fb_exchange_token": short_lived_token,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return MetaTokenExchangeResponse(**data)

    async def get_ad_accounts(self) -> list[MetaAdAccount]:
        """List all ad accounts the user has access to."""
        resp = await self._client.get(
            f"{BASE_URL}/me/adaccounts",
            params={"fields": "account_id,name,currency,account_status"},
        )
        resp.raise_for_status()
        data = resp.json().get("data", [])
        return [MetaAdAccount(**acc) for acc in data]

    async def get_account_insights(
        self, account_id: str, days: int = 30
    ) -> MetaAccountInsight:
        """Get account-level + campaign-level insights for the last N days."""
        date_preset = self._days_to_preset(days)

        # Account-level
        acc_resp = await self._client.get(
            f"{BASE_URL}/act_{account_id}/insights",
            params={
                "fields": "spend,impressions,clicks,ctr,cpc,cpm,actions,action_values",
                "date_preset": date_preset,
            },
        )
        acc_resp.raise_for_status()
        acc_data = acc_resp.json().get("data", [{}])[0] if acc_resp.json().get("data") else {}

        # Campaign-level (paginated — fetch all campaigns)
        camp_data = []
        camp_url = f"{BASE_URL}/act_{account_id}/insights"
        camp_params = {
            "fields": "campaign_id,campaign_name,spend,impressions,clicks,ctr,cpc,cpm,actions,action_values",
            "level": "campaign",
            "date_preset": date_preset,
            "limit": 100,
        }
        while camp_url:
            camp_resp = await self._client.get(camp_url, params=camp_params)
            camp_resp.raise_for_status()
            resp_json = camp_resp.json()
            camp_data.extend(resp_json.get("data", []))
            # Follow pagination cursor
            next_page = resp_json.get("paging", {}).get("next")
            if next_page:
                camp_url = next_page
                camp_params = {}  # next URL includes all params
            else:
                break

        # Parse campaigns
        campaigns = []
        for c in camp_data:
            purchases = self._extract_action(c.get("actions", []), "omni_purchase")
            purchase_value = self._extract_action_value(
                c.get("action_values", []), "omni_purchase"
            )
            spend = float(c.get("spend", 0))
            campaigns.append(
                MetaCampaignInsight(
                    campaign_id=c.get("campaign_id", ""),
                    campaign_name=c.get("campaign_name", ""),
                    status="active",
                    spend=spend,
                    impressions=int(c.get("impressions", 0)),
                    clicks=int(c.get("clicks", 0)),
                    ctr=float(c.get("ctr", 0)),
                    cpc=float(c.get("cpc", 0)),
                    cpm=float(c.get("cpm", 0)),
                    purchases=purchases,
                    purchase_value=purchase_value,
                    roas=round(purchase_value / spend, 2) if spend > 0 else 0,
                )
            )

        # Account totals
        total_spend = float(acc_data.get("spend", 0))
        total_purchases = self._extract_action(
            acc_data.get("actions", []), "omni_purchase"
        )
        total_purchase_value = self._extract_action_value(
            acc_data.get("action_values", []), "omni_purchase"
        )

        return MetaAccountInsight(
            spend=total_spend,
            impressions=int(acc_data.get("impressions", 0)),
            clicks=int(acc_data.get("clicks", 0)),
            ctr=float(acc_data.get("ctr", 0)),
            cpc=float(acc_data.get("cpc", 0)),
            cpm=float(acc_data.get("cpm", 0)),
            total_purchases=total_purchases,
            total_purchase_value=total_purchase_value,
            blended_roas=round(total_purchase_value / total_spend, 2)
            if total_spend > 0
            else 0,
            campaigns=campaigns,
        )

    async def get_campaign_insights(
        self, campaign_id: str, days: int = 30
    ) -> MetaCampaignInsight:
        """Get detailed insights for a single campaign."""
        date_preset = self._days_to_preset(days)
        resp = await self._client.get(
            f"{BASE_URL}/{campaign_id}/insights",
            params={
                "fields": "campaign_id,campaign_name,spend,impressions,clicks,ctr,cpc,cpm,actions,action_values",
                "date_preset": date_preset,
            },
        )
        resp.raise_for_status()
        data = resp.json().get("data", [{}])[0] if resp.json().get("data") else {}

        purchases = self._extract_action(data.get("actions", []), "omni_purchase")
        purchase_value = self._extract_action_value(
            data.get("action_values", []), "omni_purchase"
        )
        spend = float(data.get("spend", 0))

        return MetaCampaignInsight(
            campaign_id=data.get("campaign_id", campaign_id),
            campaign_name=data.get("campaign_name", ""),
            status="active",
            spend=spend,
            impressions=int(data.get("impressions", 0)),
            clicks=int(data.get("clicks", 0)),
            ctr=float(data.get("ctr", 0)),
            cpc=float(data.get("cpc", 0)),
            cpm=float(data.get("cpm", 0)),
            purchases=purchases,
            purchase_value=purchase_value,
            roas=round(purchase_value / spend, 2) if spend > 0 else 0,
        )

    @staticmethod
    def _extract_action(actions: list[dict], action_type: str) -> int:
        for a in actions:
            if a.get("action_type") == action_type:
                return int(a.get("value", 0))
        return 0

    @staticmethod
    def _extract_action_value(action_values: list[dict], action_type: str) -> float:
        for a in action_values:
            if a.get("action_type") == action_type:
                return float(a.get("value", 0))
        return 0.0

    @staticmethod
    def _days_to_preset(days: int) -> str:
        mapping = {7: "last_7d", 14: "last_14d", 30: "last_30d", 90: "last_90d"}
        return mapping.get(days, "last_30d")
