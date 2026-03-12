"""Agent worker — bridges the agent orchestration system to the API database.

Provides `run_cycle()` which instantiates the Supervisor, runs an agent cycle,
and persists all proposed actions as AgentAction rows in the database.
"""

from __future__ import annotations

import json
from typing import Any

import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .base_agent import AgentContext, AgentResult
from .config import AgentConfig
from .inventory_agent import InventoryAgent
from .pricing_agent import PricingAgent
from .supervisor import Supervisor
from .tools.amazon_tools import AmazonTools
from .tools.shopify_tools import ShopifyTools

logger = structlog.get_logger()


async def _load_marketplace_tools(
    db: AsyncSession, merchant_id: int
) -> tuple[ShopifyTools | None, AmazonTools | None]:
    """Load active integrations for a merchant and create marketplace tool instances."""
    from app.models.integration import Integration, IntegrationProvider, IntegrationStatus

    result = await db.execute(
        select(Integration).where(
            and_(
                Integration.merchant_id == merchant_id,
                Integration.status == IntegrationStatus.ACTIVE,
            )
        )
    )
    integrations = result.scalars().all()

    shopify_tools: ShopifyTools | None = None
    amazon_tools: AmazonTools | None = None

    for integration in integrations:
        try:
            config_data = json.loads(integration.config_json) if integration.config_json else {}
        except (json.JSONDecodeError, TypeError):
            logger.warning(
                "invalid_integration_config",
                provider=integration.provider.value,
                merchant_id=merchant_id,
            )
            continue

        if integration.provider == IntegrationProvider.SHOPIFY:
            # Accept both seed-format ("store") and full credential keys ("shop_domain")
            shop_domain = (
                config_data.get("shop_domain")
                or config_data.get("store", "")
            )
            access_token = config_data.get("access_token", "")
            if shop_domain:
                shopify_tools = ShopifyTools(
                    shop_domain=shop_domain,
                    access_token=access_token,
                )
                logger.info("shopify_tools_loaded", merchant_id=merchant_id)

        elif integration.provider == IntegrationProvider.AMAZON:
            # Accept both seed-format ("marketplace") and full credential keys ("marketplace_id")
            marketplace_id = (
                config_data.get("marketplace_id")
                or config_data.get("marketplace", "")
            )
            refresh_token = (
                config_data.get("refresh_token")
                or config_data.get("mws_auth_token", "")
            )
            if marketplace_id:
                amazon_tools = AmazonTools(
                    marketplace_id=marketplace_id,
                    refresh_token=refresh_token,
                    client_id=config_data.get("client_id", ""),
                    client_secret=config_data.get("client_secret", ""),
                )
                logger.info("amazon_tools_loaded", merchant_id=merchant_id)

    return shopify_tools, amazon_tools


async def run_cycle(
    db: AsyncSession,
    merchant_id: int,
    task_type: str = "full_cycle",
    agent_config: AgentConfig | None = None,
    payload: dict[str, Any] | None = None,
) -> AgentResult:
    """Run an agent cycle and persist results to the database.

    Args:
        db: Async database session (from the API layer).
        merchant_id: The merchant to run agents for.
        task_type: One of "full_cycle", "pricing", "inventory", "analytics".
        agent_config: Optional override config; defaults to env-based config.
        payload: Additional payload data for the agent context.
    """
    config = agent_config or AgentConfig.from_env()

    # Load marketplace tools from active integrations
    shopify_tools, amazon_tools = await _load_marketplace_tools(db, merchant_id)

    # Create agents with injected marketplace tools
    pricing_agent = PricingAgent(config, shopify=shopify_tools, amazon=amazon_tools)
    inventory_agent = InventoryAgent(config, shopify=shopify_tools, amazon=amazon_tools)

    supervisor = Supervisor(
        config,
        pricing_agent=pricing_agent,
        inventory_agent=inventory_agent,
    )

    context = AgentContext(
        merchant_id=str(merchant_id),
        trigger="api",
        payload={"task_type": task_type, **(payload or {})},
    )

    log = logger.bind(merchant_id=merchant_id, task_type=task_type, task_id=context.task_id)
    log.info("agent_cycle_started")

    try:
        result = await supervisor.run(context)

        # Persist proposed actions from the result into the DB
        proposed_actions = result.data.get("proposed_actions", [])
        await _persist_actions(db, merchant_id, result, proposed_actions)

        log.info(
            "agent_cycle_completed",
            success=result.success,
            proposed=result.actions_proposed,
            executed=result.actions_executed,
            rejected=result.actions_rejected,
            duration_ms=result.duration_ms,
        )
        return result
    except Exception as exc:
        log.error("agent_cycle_failed", error=str(exc))
        raise
    finally:
        await supervisor.close()
        # Close marketplace tool HTTP clients
        if shopify_tools:
            await shopify_tools.close()
        if amazon_tools:
            await amazon_tools.close()


async def _persist_actions(
    db: AsyncSession,
    merchant_id: int,
    result: AgentResult,
    proposed_actions: list[dict[str, Any]],
) -> None:
    """Write agent-proposed actions into the agent_actions table.

    Maps the agent system's Pydantic ProposedAction schema to the API's
    SQLAlchemy AgentAction model, bridging the two type systems.
    """
    # Import API-side models inside function to avoid circular imports
    # when running from the API context
    from app.models.agent_action import ActionStatus  # noqa: E402
    from app.models.agent_action import AgentAction as DBAgentAction  # noqa: E402
    from app.models.agent_action import AgentType as DBAgentType  # noqa: E402
    from app.models.agent_action import RiskLevel as DBRiskLevel  # noqa: E402

    # Also persist from sub_results if this was a full_cycle
    all_actions = list(proposed_actions)
    for sub in result.data.get("sub_results", []):
        if isinstance(sub, dict):
            all_actions.extend(sub.get("data", {}).get("proposed_actions", []))

    if not all_actions:
        # If no explicit proposed_actions, create a summary action from the result
        if result.actions_proposed > 0 or result.summary:
            agent_type_str = _extract_agent_type(result)
            try:
                db_agent_type = DBAgentType(agent_type_str)
            except ValueError:
                db_agent_type = DBAgentType.ANALYTICS

            action = DBAgentAction(
                merchant_id=merchant_id,
                agent_type=db_agent_type,
                action_type="cycle_summary",
                description=result.summary or f"Agent cycle: {result.agent_name}",
                risk_level=DBRiskLevel.LOW,
                status=ActionStatus.EXECUTED if result.success else ActionStatus.REJECTED,
                metadata_json=json.dumps({
                    "task_id": result.task_id,
                    "actions_proposed": result.actions_proposed,
                    "actions_executed": result.actions_executed,
                    "actions_rejected": result.actions_rejected,
                    "duration_ms": result.duration_ms,
                    "errors": result.errors,
                }),
            )
            db.add(action)
        return

    for action_data in all_actions:
        if isinstance(action_data, dict):
            agent_type_str = action_data.get("agent_type", "analytics")
            risk_level_str = action_data.get("risk_level", "low")
        else:
            # ProposedAction Pydantic model
            agent_type_str = action_data.agent_type
            risk_level_str = action_data.risk_level

        # Map agent-side enum values to DB-side enum values
        # Skip "supervisor" type which doesn't exist in DB enum
        if agent_type_str == "supervisor":
            agent_type_str = "analytics"

        try:
            db_agent_type = DBAgentType(agent_type_str)
        except ValueError:
            db_agent_type = DBAgentType.ANALYTICS

        try:
            db_risk_level = DBRiskLevel(risk_level_str)
        except ValueError:
            db_risk_level = DBRiskLevel.LOW

        params = action_data.get("parameters", {}) if isinstance(action_data, dict) else action_data.parameters
        description = action_data.get("description", "") if isinstance(action_data, dict) else action_data.description
        action_type = action_data.get("action_type", "unknown") if isinstance(action_data, dict) else action_data.action_type

        action = DBAgentAction(
            merchant_id=merchant_id,
            agent_type=db_agent_type,
            action_type=action_type,
            description=description[:1000],  # Respect column limit
            risk_level=db_risk_level,
            status=ActionStatus.PROPOSED,
            metadata_json=json.dumps(params, default=str) if params else None,
        )
        db.add(action)

    await db.flush()


def _extract_agent_type(result: AgentResult) -> str:
    """Best-effort extraction of agent type from a result."""
    name = result.agent_name
    if name in ("pricing", "inventory", "analytics", "safety"):
        return name
    return "analytics"
