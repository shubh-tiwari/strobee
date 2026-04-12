import httpx
from google.ads.googleads.client import GoogleAdsClient as GAdsClient
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from service.config import get_settings
from service.google.models import (
    GoogleTokenResponse,
    GoogleCampaignMetric,
    GoogleKeywordMetric,
    GoogleAccountInsight,
)

SCOPES = ["https://www.googleapis.com/auth/adwords"]


class GoogleAdsClient:
    """Client for Google Ads API using GAQL queries."""

    def __init__(self, refresh_token: str, customer_id: str):
        self.customer_id = customer_id.replace("-", "")
        settings = get_settings()
        self.gads_client = GAdsClient.load_from_dict(
            {
                "developer_token": settings.google_developer_token,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": refresh_token,
                "use_proto_plus": True,
            }
        )

    @staticmethod
    async def exchange_code(code: str, redirect_uri: str) -> GoogleTokenResponse:
        """Exchange OAuth authorization code for tokens."""
        settings = get_settings()
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return GoogleTokenResponse(
                access_token=data["access_token"],
                refresh_token=data.get("refresh_token", ""),
                expires_in=data.get("expires_in", 3600),
                token_type=data.get("token_type", "Bearer"),
            )

    def get_campaign_performance(self, days: int = 30) -> list[GoogleCampaignMetric]:
        """Fetch campaign-level performance using GAQL."""
        ga_service = self.gads_client.get_service("GoogleAdsService")
        query = f"""
            SELECT
                campaign.id,
                campaign.name,
                campaign.status,
                metrics.cost_micros,
                metrics.impressions,
                metrics.clicks,
                metrics.ctr,
                metrics.conversions,
                metrics.conversions_value,
                metrics.cost_per_conversion
            FROM campaign
            WHERE segments.date DURING LAST_{days}_DAYS
                AND campaign.status != 'REMOVED'
            ORDER BY metrics.cost_micros DESC
        """
        # GAQL only supports LAST_7_DAYS, LAST_14_DAYS, LAST_30_DAYS
        query = query.replace(f"LAST_{days}_DAYS", self._days_to_gaql(days))

        response = ga_service.search(customer_id=self.customer_id, query=query)

        campaigns = []
        for row in response:
            spend = row.metrics.cost_micros / 1_000_000
            conv_value = row.metrics.conversions_value
            campaigns.append(
                GoogleCampaignMetric(
                    campaign_id=str(row.campaign.id),
                    campaign_name=row.campaign.name,
                    status=row.campaign.status.name,
                    spend=round(spend, 2),
                    impressions=row.metrics.impressions,
                    clicks=row.metrics.clicks,
                    ctr=round(row.metrics.ctr * 100, 2),
                    conversions=round(row.metrics.conversions, 2),
                    conversions_value=round(conv_value, 2),
                    cost_per_conversion=round(
                        row.metrics.cost_per_conversion / 1_000_000, 2
                    )
                    if row.metrics.cost_per_conversion
                    else 0,
                    roas=round(conv_value / spend, 2) if spend > 0 else 0,
                )
            )
        return campaigns

    def get_keyword_performance(
        self, days: int = 30, limit: int = 50
    ) -> list[GoogleKeywordMetric]:
        """Fetch keyword-level performance."""
        ga_service = self.gads_client.get_service("GoogleAdsService")
        query = f"""
            SELECT
                ad_group_criterion.keyword.text,
                ad_group_criterion.keyword.match_type,
                campaign.name,
                ad_group.name,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.conversions,
                ad_group_criterion.quality_info.quality_score
            FROM keyword_view
            WHERE segments.date DURING {self._days_to_gaql(days)}
            ORDER BY metrics.cost_micros DESC
            LIMIT {limit}
        """

        response = ga_service.search(customer_id=self.customer_id, query=query)

        keywords = []
        for row in response:
            keywords.append(
                GoogleKeywordMetric(
                    keyword=row.ad_group_criterion.keyword.text,
                    match_type=row.ad_group_criterion.keyword.match_type.name,
                    campaign_name=row.campaign.name,
                    ad_group_name=row.ad_group.name,
                    impressions=row.metrics.impressions,
                    clicks=row.metrics.clicks,
                    spend=round(row.metrics.cost_micros / 1_000_000, 2),
                    conversions=round(row.metrics.conversions, 2),
                    quality_score=row.ad_group_criterion.quality_info.quality_score
                    if row.ad_group_criterion.quality_info.quality_score
                    else None,
                )
            )
        return keywords

    def get_account_insights(self, days: int = 30) -> GoogleAccountInsight:
        """Get full account snapshot: totals + campaign breakdown."""
        campaigns = self.get_campaign_performance(days)

        total_spend = sum(c.spend for c in campaigns)
        total_impressions = sum(c.impressions for c in campaigns)
        total_clicks = sum(c.clicks for c in campaigns)
        total_conversions = sum(c.conversions for c in campaigns)
        total_conversions_value = sum(c.conversions_value for c in campaigns)

        return GoogleAccountInsight(
            total_spend=round(total_spend, 2),
            total_impressions=total_impressions,
            total_clicks=total_clicks,
            total_conversions=round(total_conversions, 2),
            total_conversions_value=round(total_conversions_value, 2),
            blended_roas=round(total_conversions_value / total_spend, 2)
            if total_spend > 0
            else 0,
            blended_ctr=round((total_clicks / total_impressions) * 100, 2)
            if total_impressions > 0
            else 0,
            campaigns=campaigns,
        )

    @staticmethod
    def _days_to_gaql(days: int) -> str:
        mapping = {7: "LAST_7_DAYS", 14: "LAST_14_DAYS", 30: "LAST_30_DAYS"}
        return mapping.get(days, "LAST_30_DAYS")
