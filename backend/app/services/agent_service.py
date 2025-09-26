import structlog
import asyncio

from typing import Dict, List, Any
from datetime import datetime


from app.config import settings
from app.models.campaign import CampaignBrief, CampaignResult

logger = structlog.get_logger()


class AgentService:
    """AI-driven agent for monitoring and managing campaigns"""

    def __init__(self):
        self.active_campaigns: Dict[str, Dict] = {}
        self.monitoring_enabled = True
        self.alert_thresholds = {
            "min_compliance_score": 0.6,
            "max_processing_time": 300,  # 5 minutes
            "min_asset_count": 3,
        }

    async def notify_campaign_started(self, campaign_id: str, brief: CampaignBrief):
        """
        Register a new campaign for monitoring

        Args:
            brief: Campaign brief that was started
        """
        logger.info(f"Notifying start of campaign {brief}")
        try:
            campaign_info = {
                "campaign_id": campaign_id,
                "start_time": datetime.utcnow(),
                "products_count": len(brief["products"]),
                "target_region": brief.get("target_region"),
                "expected_assets": len(brief["products"]) * len(brief["aspect_ratios"]),
                "status": "processing",
                "alerts_sent": [],
            }

            self.active_campaigns[campaign_id] = campaign_info

            logger.info(
                "campaign_monitoring_started",
                campaign_id=campaign_id,
                expected_assets=campaign_info["expected_assets"],
            )

            asyncio.create_task(self._monitor_campaign_progress(campaign_id))

        except Exception as e:
            logger.error(
                "campaign_monitoring_setup_failed",
                campaign_id=campaign_id,
                error=str(e),
                exc_info=True,
            )

    async def notify_campaign_completed(
        self, result: CampaignResult, compliance_summary: Dict[str, Any]
    ):
        """
        Handle campaign completion notification

        Args:
            result: Completed campaign result
            compliance_summary: Overall compliance summary
        """
        try:
            campaign_id = result.campaign_id

            if campaign_id in self.active_campaigns:
                self.active_campaigns[campaign_id]["status"] = "completed"
                self.active_campaigns[campaign_id]["end_time"] = datetime.utcnow()

            await self._analyze_campaign_results(result, compliance_summary)

            logger.info(
                "campaign_completion_processed",
                campaign_id=campaign_id,
                assets_generated=len(result.generated_assets),
                overall_score=compliance_summary.get("overall_score", 0),
            )

        except Exception as e:
            logger.error(
                "campaign_completion_processing_failed",
                campaign_id=result.campaign_id,
                error=str(e),
                exc_info=True,
            )

    async def notify_campaign_failed(self, campaign_id: str, error_message: str):
        """
        Handle campaign failure notification

        Args:
            campaign_id: Failed campaign ID
            error_message: Error description
        """
        try:
            if campaign_id in self.active_campaigns:
                self.active_campaigns[campaign_id]["status"] = "failed"
                self.active_campaigns[campaign_id]["error"] = error_message

            await self._send_failure_alert(campaign_id, error_message)

            logger.error(
                "campaign_failure_processed",
                campaign_id=campaign_id,
                error=error_message,
            )

        except Exception as e:
            logger.error(
                "campaign_failure_processing_failed",
                campaign_id=campaign_id,
                error=str(e),
                exc_info=True,
            )

    async def generate_stakeholder_email(
        self, issue_type: str, campaign_ids: List[str], details: Dict[str, Any]
    ) -> str:
        """
        Generate stakeholder communication email

        Args:
            issue_type: Type of issue (delay, quality, failure, etc.)
            campaign_ids: Affected campaign IDs
            details: Additional details for context

        Returns:
            Formatted email content
        """
        try:
            if issue_type == "api_provisioning_delay":
                subject = "Creative Campaign Delays Due to GenAI API Issues"
                body = self._generate_api_delay_email(campaign_ids, details)
            elif issue_type == "quality_issues":
                subject = "Quality Review Required for Recent Campaigns"
                body = self._generate_quality_alert_email(campaign_ids, details)
            elif issue_type == "compliance_failures":
                subject = "Compliance Review Needed for Campaign Assets"
                body = self._generate_compliance_alert_email(campaign_ids, details)
            else:
                subject = "Creative Pipeline Status Update"
                body = self._generate_generic_status_email(campaign_ids, details)

            email_content = f"""Subject: {subject}

{body}

---
This email was automatically generated by the Creative Automation Pipeline.
For immediate assistance, please contact the technical team.

Best regards,
Creative Automation System
"""

            logger.info(
                "stakeholder_email_generated",
                issue_type=issue_type,
                campaign_count=len(campaign_ids),
            )

            return email_content

        except Exception as e:
            logger.error(
                "stakeholder_email_generation_failed",
                issue_type=issue_type,
                error=str(e),
                exc_info=True,
            )
            return f"Error generating email for {issue_type}. Please contact technical team."

    async def get_monitoring_dashboard_data(self) -> Dict[str, Any]:
        """
        Get current monitoring dashboard data

        Returns:
            Dashboard data dictionary
        """
        try:
            current_time = datetime.utcnow()

            total_campaigns = len(self.active_campaigns)
            active_processing = len(
                [
                    c
                    for c in self.active_campaigns.values()
                    if c["status"] == "processing"
                ]
            )
            completed_today = len(
                [
                    c
                    for c in self.active_campaigns.values()
                    if c["status"] == "completed"
                    and c.get("end_time", datetime.min).date() == current_time.date()
                ]
            )

            recent_campaigns = [
                c
                for c in self.active_campaigns.values()
                if c.get("end_time") and (current_time - c["end_time"]).days <= 1
            ]

            avg_processing_time = 0
            if recent_campaigns:
                processing_times = [
                    (c.get("end_time") - c["start_time"]).total_seconds()
                    for c in recent_campaigns
                    if c.get("end_time")
                ]
                if processing_times:
                    avg_processing_time = sum(processing_times) / len(processing_times)

            dashboard_data = {
                "timestamp": current_time.isoformat(),
                "overview": {
                    "total_campaigns": total_campaigns,
                    "active_processing": active_processing,
                    "completed_today": completed_today,
                    "avg_processing_time_seconds": round(avg_processing_time, 2),
                },
                "alerts": await self._get_active_alerts(),
                "performance": {
                    "campaigns_last_24h": len(recent_campaigns),
                    "success_rate": self._calculate_success_rate(),
                    "avg_compliance_score": self._calculate_avg_compliance_score(),
                },
            }

            return dashboard_data

        except Exception as e:
            logger.error(
                "dashboard_data_generation_failed", error=str(e), exc_info=True
            )
            return {"error": "Failed to generate dashboard data"}

    async def _monitor_campaign_progress(self, campaign_id: str):
        """
        Background monitoring of campaign progress
        """
        try:
            max_monitoring_time = 600
            check_interval = 30
            checks_performed = 0

            while checks_performed * check_interval < max_monitoring_time:
                await asyncio.sleep(check_interval)

                if campaign_id not in self.active_campaigns:
                    break

                campaign_info = self.active_campaigns[campaign_id]

                if campaign_info["status"] != "processing":
                    break

                elapsed_time = (
                    datetime.utcnow() - campaign_info["start_time"]
                ).total_seconds()
                if elapsed_time > self.alert_thresholds["max_processing_time"]:
                    await self._send_timeout_alert(campaign_id, elapsed_time)

                checks_performed += 1

        except Exception as e:
            logger.error(
                "campaign_monitoring_failed",
                campaign_id=campaign_id,
                error=str(e),
                exc_info=True,
            )

    async def _analyze_campaign_results(
        self, result: CampaignResult, compliance_summary: Dict[str, Any]
    ):
        """
        Analyze campaign results and trigger alerts if needed
        """
        try:
            issues = []

            generated_count = len(result.generated_assets)
            expected_count = self.active_campaigns.get(result.campaign_id, {}).get(
                "expected_assets", 0
            )

            if generated_count < self.alert_thresholds["min_asset_count"]:
                issues.append(
                    f"Only {generated_count} assets generated (expected {expected_count})"
                )

            overall_score = compliance_summary.get("overall_score", 1.0)
            if overall_score < self.alert_thresholds["min_compliance_score"]:
                issues.append(f"Low compliance score: {overall_score:.2f}")

            if (
                result.total_processing_time
                > self.alert_thresholds["max_processing_time"]
            ):
                issues.append(
                    f"Long processing time: {result.total_processing_time:.1f}s"
                )

            if issues:
                await self._send_quality_alert(result.campaign_id, issues)

        except Exception as e:
            logger.error(
                "campaign_analysis_failed",
                campaign_id=result.campaign_id,
                error=str(e),
                exc_info=True,
            )

    def _generate_api_delay_email(
        self, campaign_ids: List[str], details: Dict[str, Any]
    ) -> str:
        """Generate email for API provisioning delays"""
        return f"""Dear Marketing Leadership,

We are experiencing delays in our creative campaign generation due to GenAI API provisioning issues.

Affected Campaigns: {len(campaign_ids)} campaigns
Estimated Delay: {details.get('estimated_delay', '2-4 hours')}
Issue: {details.get('issue_description', 'OpenAI API rate limits or service disruption')}

Current Status:
- Our technical team is actively working on resolution
- Alternative processing methods are being evaluated
- Affected campaigns will be automatically resumed once service is restored

Impact Assessment:
- Campaign launch timelines may be delayed by {details.get('delay_hours', '2-4')} hours
- Quality and compliance standards remain unchanged
- No additional costs expected

Next Steps:
1. We will provide hourly updates on resolution progress
2. Priority campaigns can be manually expedited once service resumes
3. Alternative creative solutions are available if critical deadlines are at risk

We apologize for any inconvenience and will ensure all campaigns are completed to our usual high standards.
"""

    def _generate_quality_alert_email(
        self, campaign_ids: List[str], details: Dict[str, Any]
    ) -> str:
        """Generate email for quality issues"""
        return f"""Dear Creative Team,

Our automated quality monitoring has identified campaigns requiring review.

Campaigns Flagged: {len(campaign_ids)}
Primary Concerns:
- {details.get('main_issues', ['Compliance scores below threshold', 'Image quality inconsistencies'])}

Recommended Actions:
1. Review flagged assets for brand compliance
2. Check image quality standards
3. Verify copy meets legal requirements
4. Approve or request regeneration as needed

The campaigns are currently held for review and will not be published until manually approved.
"""

    def _generate_compliance_alert_email(
        self, campaign_ids: List[str], details: Dict[str, Any]
    ) -> str:
        """Generate email for compliance failures"""
        return f"""Dear Compliance Team,

Automated compliance checks have flagged {len(campaign_ids)} campaigns for review.

Issues Detected:
- Brand guideline deviations: {details.get('brand_issues', 0)} campaigns
- Legal compliance concerns: {details.get('legal_issues', 0)} campaigns
- Quality standard failures: {details.get('quality_issues', 0)} campaigns

All flagged campaigns have been automatically quarantined pending manual review.
Detailed compliance reports are available in the system dashboard.
"""

    def _generate_generic_status_email(
        self, campaign_ids: List[str], details: Dict[str, Any]
    ) -> str:
        """Generate generic status update email"""
        return f"""Dear Team,

Creative Pipeline Status Update

Campaigns in Scope: {len(campaign_ids)}
Status: {details.get('status', 'Processing')}
Additional Information: {details.get('message', 'Regular status update')}

Please contact the technical team if you have any questions.
"""

    async def _send_timeout_alert(self, campaign_id: str, elapsed_time: float):
        """Send timeout alert for long-running campaigns"""
        logger.warning(
            "campaign_timeout_alert", campaign_id=campaign_id, elapsed_time=elapsed_time
        )
        # In production, this would send actual notifications (email, Slack, etc.)

    async def _send_failure_alert(self, campaign_id: str, error_message: str):
        """Send failure alert"""
        logger.error(
            "campaign_failure_alert", campaign_id=campaign_id, error=error_message
        )

    async def _send_quality_alert(self, campaign_id: str, issues: List[str]):
        """Send quality alert"""
        logger.warning("campaign_quality_alert", campaign_id=campaign_id, issues=issues)

    async def _get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get list of active alerts"""
        alerts = []
        current_time = datetime.utcnow()

        for campaign_id, info in self.active_campaigns.items():
            if info["status"] == "processing":
                elapsed = (current_time - info["start_time"]).total_seconds()
                if elapsed > self.alert_thresholds["max_processing_time"]:
                    alerts.append(
                        {
                            "type": "timeout",
                            "campaign_id": campaign_id,
                            "elapsed_time": elapsed,
                            "message": f"Campaign {campaign_id} processing for {elapsed/60:.1f} minutes",
                        }
                    )

        return alerts

    def _calculate_success_rate(self) -> float:
        """Calculate recent success rate"""
        if not self.active_campaigns:
            return 1.0

        recent_campaigns = [
            c
            for c in self.active_campaigns.values()
            if c.get("end_time") and (datetime.utcnow() - c["end_time"]).days <= 1
        ]

        if not recent_campaigns:
            return 1.0

        successful = len([c for c in recent_campaigns if c["status"] == "completed"])
        return successful / len(recent_campaigns)

    def _calculate_avg_compliance_score(self) -> float:
        """Calculate average compliance score"""
        # This would be calculated from actual campaign results
        # For now, return a placeholder value
        return 0.85
