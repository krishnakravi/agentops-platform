"""PostgreSQL-backed long-term memory for persistent agent knowledge.

Stores historical decisions, learned preferences, pattern recognition data,
and agent performance metrics.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class DecisionRecord(BaseModel):
    """A historical record of a decision made by an agent."""

    decision_id: str
    agent_name: str
    merchant_id: str
    action_type: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    outcome: dict[str, Any] = Field(default_factory=dict)
    success: bool
    reasoning: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MerchantPreference(BaseModel):
    """Learned preferences for a specific merchant."""

    merchant_id: str
    preference_key: str
    preference_value: Any
    confidence: float = 0.5
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PerformanceMetric(BaseModel):
    """Agent performance metric data point."""

    agent_name: str
    merchant_id: str
    metric_name: str
    metric_value: float
    period_start: datetime
    period_end: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class LongTermMemory:
    """Persistent memory store backed by PostgreSQL (via asyncpg).

    Parameters
    ----------
    pool:
        An ``asyncpg.Pool`` instance (or compatible mock for tests).
    """

    def __init__(self, pool: Any) -> None:
        self._pool = pool

    # ------------------------------------------------------------------
    # Schema bootstrap
    # ------------------------------------------------------------------

    async def ensure_schema(self) -> None:
        """Create tables if they do not exist."""
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_decisions (
                    decision_id  TEXT PRIMARY KEY,
                    agent_name   TEXT NOT NULL,
                    merchant_id  TEXT NOT NULL,
                    action_type  TEXT NOT NULL,
                    parameters   JSONB NOT NULL DEFAULT '{}',
                    outcome      JSONB NOT NULL DEFAULT '{}',
                    success      BOOLEAN NOT NULL,
                    reasoning    TEXT NOT NULL DEFAULT '',
                    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                CREATE INDEX IF NOT EXISTS idx_decisions_merchant
                    ON agent_decisions (merchant_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_decisions_agent
                    ON agent_decisions (agent_name, created_at DESC);

                CREATE TABLE IF NOT EXISTS merchant_preferences (
                    merchant_id      TEXT NOT NULL,
                    preference_key   TEXT NOT NULL,
                    preference_value JSONB NOT NULL,
                    confidence       DOUBLE PRECISION NOT NULL DEFAULT 0.5,
                    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (merchant_id, preference_key)
                );

                CREATE TABLE IF NOT EXISTS agent_performance (
                    id            BIGSERIAL PRIMARY KEY,
                    agent_name    TEXT NOT NULL,
                    merchant_id   TEXT NOT NULL,
                    metric_name   TEXT NOT NULL,
                    metric_value  DOUBLE PRECISION NOT NULL,
                    period_start  TIMESTAMPTZ NOT NULL,
                    period_end    TIMESTAMPTZ NOT NULL,
                    metadata      JSONB NOT NULL DEFAULT '{}',
                    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                CREATE INDEX IF NOT EXISTS idx_perf_agent
                    ON agent_performance (agent_name, metric_name, period_start DESC);
                """
            )
        logger.info("ltm_schema_ensured")

    # ------------------------------------------------------------------
    # Decision records
    # ------------------------------------------------------------------

    async def store_decision(self, record: DecisionRecord) -> None:
        """Persist a decision record."""
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO agent_decisions
                    (decision_id, agent_name, merchant_id, action_type,
                     parameters, outcome, success, reasoning, created_at)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
                ON CONFLICT (decision_id) DO NOTHING
                """,
                record.decision_id,
                record.agent_name,
                record.merchant_id,
                record.action_type,
                json.dumps(record.parameters),
                json.dumps(record.outcome),
                record.success,
                record.reasoning,
                record.created_at,
            )

    async def get_decisions(
        self,
        merchant_id: str,
        agent_name: str | None = None,
        action_type: str | None = None,
        limit: int = 50,
    ) -> list[DecisionRecord]:
        """Query historical decisions."""
        clauses = ["merchant_id = $1"]
        params: list[Any] = [merchant_id]
        idx = 2
        if agent_name:
            clauses.append(f"agent_name = ${idx}")
            params.append(agent_name)
            idx += 1
        if action_type:
            clauses.append(f"action_type = ${idx}")
            params.append(action_type)
            idx += 1
        where = " AND ".join(clauses)
        query = f"SELECT * FROM agent_decisions WHERE {where} ORDER BY created_at DESC LIMIT {limit}"
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        return [
            DecisionRecord(
                decision_id=r["decision_id"],
                agent_name=r["agent_name"],
                merchant_id=r["merchant_id"],
                action_type=r["action_type"],
                parameters=json.loads(r["parameters"]) if isinstance(r["parameters"], str) else r["parameters"],
                outcome=json.loads(r["outcome"]) if isinstance(r["outcome"], str) else r["outcome"],
                success=r["success"],
                reasoning=r["reasoning"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Merchant preferences
    # ------------------------------------------------------------------

    async def set_preference(self, pref: MerchantPreference) -> None:
        """Upsert a merchant preference."""
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO merchant_preferences
                    (merchant_id, preference_key, preference_value, confidence, updated_at)
                VALUES ($1,$2,$3,$4,$5)
                ON CONFLICT (merchant_id, preference_key) DO UPDATE SET
                    preference_value = EXCLUDED.preference_value,
                    confidence = EXCLUDED.confidence,
                    updated_at = EXCLUDED.updated_at
                """,
                pref.merchant_id,
                pref.preference_key,
                json.dumps(pref.preference_value),
                pref.confidence,
                pref.updated_at,
            )

    async def get_preference(
        self, merchant_id: str, key: str
    ) -> MerchantPreference | None:
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM merchant_preferences WHERE merchant_id=$1 AND preference_key=$2",
                merchant_id,
                key,
            )
        if row is None:
            return None
        val = row["preference_value"]
        return MerchantPreference(
            merchant_id=row["merchant_id"],
            preference_key=row["preference_key"],
            preference_value=json.loads(val) if isinstance(val, str) else val,
            confidence=row["confidence"],
            updated_at=row["updated_at"],
        )

    async def get_all_preferences(self, merchant_id: str) -> list[MerchantPreference]:
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM merchant_preferences WHERE merchant_id=$1",
                merchant_id,
            )
        return [
            MerchantPreference(
                merchant_id=r["merchant_id"],
                preference_key=r["preference_key"],
                preference_value=json.loads(r["preference_value"]) if isinstance(r["preference_value"], str) else r["preference_value"],
                confidence=r["confidence"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Performance metrics
    # ------------------------------------------------------------------

    async def store_metric(self, metric: PerformanceMetric) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO agent_performance
                    (agent_name, merchant_id, metric_name, metric_value,
                     period_start, period_end, metadata)
                VALUES ($1,$2,$3,$4,$5,$6,$7)
                """,
                metric.agent_name,
                metric.merchant_id,
                metric.metric_name,
                metric.metric_value,
                metric.period_start,
                metric.period_end,
                json.dumps(metric.metadata),
            )

    async def get_metrics(
        self,
        agent_name: str,
        metric_name: str,
        limit: int = 100,
    ) -> list[PerformanceMetric]:
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT * FROM agent_performance
                WHERE agent_name=$1 AND metric_name=$2
                ORDER BY period_start DESC LIMIT $3
                """,
                agent_name,
                metric_name,
                limit,
            )
        return [
            PerformanceMetric(
                agent_name=r["agent_name"],
                merchant_id=r["merchant_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                period_start=r["period_start"],
                period_end=r["period_end"],
                metadata=json.loads(r["metadata"]) if isinstance(r["metadata"], str) else r["metadata"],
            )
            for r in rows
        ]
