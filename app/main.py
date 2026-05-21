from time import perf_counter

from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from app.config import settings
from app.models.request_models import CypherQueryRequest, CypherQueryResponse
from app.core.audit_logger import AuditLogger, query_hash, timestamp_utc
from app.core.auth import resolve_user_id
from app.core.event_broker import create_event_broker
from app.core.policy_manager import PolicyManager
from app.core.query_executor import QueryExecutor
from app.core.query_rewriter import QueryRewriter
from app.core.request_broker import (
    RequestBrokerExecutionError,
    RequestBrokerOverloaded,
    RequestBrokerTimeout,
    create_request_broker,
)

# Инициализация компонентов
policy_manager = PolicyManager(settings)
query_rewriter = QueryRewriter(policy_manager)
query_executor = QueryExecutor(settings)
audit_logger = AuditLogger(settings.AUDIT_LOG_PATH)
event_broker = create_event_broker(settings, audit_logger.log)
request_broker = create_request_broker(settings, query_executor)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await event_broker.start()
    await request_broker.start()
    try:
        yield
    finally:
        await request_broker.stop()
        await event_broker.stop()
        policy_manager.close()
        query_executor.close()


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

@app.get("/")
async def root():
    return {"message": f"Welcome to {settings.APP_NAME}", "status": "running"}

@app.post("/api/v1/cypher", response_model=CypherQueryResponse)
async def execute_cypher(
    request: CypherQueryRequest, 
    x_user_id: str | None = Header(None, description="Debug fallback: идентификатор пользователя для ГКД"),
    authorization: str | None = Header(None, description="JWT Bearer token"),
):
    """
    Эндпоинт для приема и модификации Cypher-запросов.
    """
    try:
        if not isinstance(x_user_id, str):
            x_user_id = None
        if not isinstance(authorization, str):
            authorization = None
        user_id = resolve_user_id(authorization, x_user_id)
        started_at = perf_counter()
        rewrite_result = query_rewriter.rewrite_with_metadata(request.query, user_id)
        transformation_time_ms = (perf_counter() - started_at) * 1000

        if not rewrite_result.supported:
            response = CypherQueryResponse(
                original_query=request.query,
                rewritten_query=rewrite_result.rewritten_query,
                user_id=user_id,
                status="blocked",
                action=rewrite_result.action,
                target_labels=rewrite_result.target_labels,
                dry_run=request.dry_run,
                decision=rewrite_result.decision,
                applied_policies=rewrite_result.applied_policies,
                explanation=_build_explanation(rewrite_result, request),
                transformation_time_ms=transformation_time_ms,
            )
            if request.audit:
                await _publish_audit_event(response, request.query)
            return response

        records = []
        counters = {}
        execution_time_ms = None
        if not request.dry_run:
            execution_parameters = dict(request.parameters)
            execution_parameters["security_user_id"] = user_id
            execution_result = await request_broker.execute(
                rewrite_result.rewritten_query,
                execution_parameters,
            )
            records = execution_result.records
            counters = execution_result.counters
            execution_time_ms = execution_result.execution_time_ms
        
        response = CypherQueryResponse(
            original_query=request.query,
            rewritten_query=rewrite_result.rewritten_query,
            user_id=user_id,
            status="dry_run" if request.dry_run else "success",
            action=rewrite_result.action,
            target_labels=rewrite_result.target_labels,
            dry_run=request.dry_run,
            decision=rewrite_result.decision,
            applied_policies=rewrite_result.applied_policies,
            explanation=_build_explanation(rewrite_result, request),
            records=records,
            result_count=len(records),
            counters=counters,
            transformation_time_ms=transformation_time_ms,
            execution_time_ms=execution_time_ms,
        )
        if request.audit:
            await _publish_audit_event(response, request.query)
        return response
    except RequestBrokerOverloaded as e:
        raise HTTPException(status_code=503, detail=str(e))
    except RequestBrokerTimeout as e:
        raise HTTPException(status_code=504, detail=str(e))
    except RequestBrokerExecutionError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/explain", response_model=CypherQueryResponse)
async def explain_cypher(
    request: CypherQueryRequest,
    x_user_id: str | None = Header(None, description="Debug fallback: идентификатор пользователя для ГКД"),
    authorization: str | None = Header(None, description="JWT Bearer token"),
):
    request.dry_run = True
    request.explain = True
    return await execute_cypher(request, x_user_id, authorization)


@app.get("/api/v1/broker/status")
async def broker_status():
    return {
        "audit_broker": event_broker.status(),
        "request_broker": request_broker.status(),
    }


def _build_explanation(rewrite_result, request: CypherQueryRequest):
    if not request.explain:
        return {}
    return {
        "decision": rewrite_result.decision,
        "blocked_reason": rewrite_result.blocked_reason,
        "action": rewrite_result.action,
        "target_labels": rewrite_result.target_labels,
        "policy_count": len(rewrite_result.applied_policies),
        "policy_names": [policy["name"] for policy in rewrite_result.applied_policies],
        "dry_run": request.dry_run,
    }


async def _publish_audit_event(response: CypherQueryResponse, query: str):
    await event_broker.publish(
        {
            "timestamp": timestamp_utc(),
            "user_id": response.user_id,
            "action": response.action,
            "decision": response.decision,
            "status": response.status,
            "target_labels": ",".join(response.target_labels),
            "policies": ",".join(policy["name"] for policy in response.applied_policies),
            "query_hash": query_hash(query),
            "result_count": response.result_count,
            "transformation_time_ms": f"{response.transformation_time_ms:.3f}",
            "execution_time_ms": "" if response.execution_time_ms is None else f"{response.execution_time_ms:.3f}",
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
