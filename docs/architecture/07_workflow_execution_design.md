# AIBOS — Workflow Execution & Orchestration Design
**Version:** 1.0.0  
**Engine:** LangGraph StateGraph + PostgreSQL Checkpointing + Redis Event Bus

---

## 1. Multi-Agent StateGraph Workflow

The orchestrator and department agents operate as a hierarchically nested LangGraph:

```mermaid
stateDiagram-v2
    [*] --> InitializeTask
    InitializeTask --> RetrieveBusinessContext
    RetrieveBusinessContext --> FormulatePlan
    
    state PlanExecutionLoop {
        [*] --> SelectNextStep
        SelectNextStep --> EvaluateToolRequired
        
        state ToolBranch <<choice>>
        EvaluateToolRequired --> ToolBranch
        
        ToolBranch --> ExecuteAutonomousTool: Tier 1 or Tier 2
        ExecuteAutonomousTool --> ProcessToolResult
        
        ToolBranch --> AwaitHumanApproval: Tier 3 Consequential
        AwaitHumanApproval --> ProcessApprovalDecision
        
        ProcessApprovalDecision --> ExecuteApprovedTool: Approved
        ProcessApprovalDecision --> PlanAlternativeStep: Rejected
        ExecuteApprovedTool --> ProcessToolResult
        
        ProcessToolResult --> CheckGoalFulfilled
        PlanAlternativeStep --> CheckGoalFulfilled
        
        CheckGoalFulfilled --> SelectNextStep: More Steps
    }
    
    CheckGoalFulfilled --> SynthesizeFinalArtifact: Completed
    SynthesizeFinalArtifact --> DeliverResult
    DeliverResult --> [*]
```

---

## 2. Checkpointing and State Pausing (HITL)

When an agent reaches a Tier 3 action:
1. **Interrupt Signal:** The node yields an `interrupt_before=["execute_consequential_tool"]`.
2. **State Snapshot:** LangGraph serializes the current graph state (including execution stack, tool parameters, and message memory) into PostgreSQL via `AsyncPostgresSaver`.
3. **Approval Ticket Created:** An `approval_ticket` row is created with state `PENDING` and expiration (e.g., 24 hours).
4. **WebSocket Broadcast:** The frontend client listening on `/ws/tasks/{task_id}` receives an `approval_required` event with the action diff.
5. **Resume on Decision:**
   - When the user approves via `POST /api/v1/approvals/{id}/decision`:
   - The API pushes a resume command into Redis.
   - The worker loads the state from the PostgreSQL checkpoint and resumes graph execution from the exact interrupted node.

---

## 3. Real-Time Streaming & Event Bus

- **Redis Pub/Sub:** Acts as the low-latency message broker between distributed LangGraph workers and the FastAPI WebSocket gateway.
- **Topics:**
  - `tenant:{tenant_id}:events`
  - `task:{task_id}:stream`
- **Stream Message Schema:**
```json
{
  "event_id": "evt_01...",
  "task_id": "task_uuid",
  "step": 3,
  "agent": "Finance Specialist",
  "type": "THOUGHT | TOOL_CALL | APPROVAL_REQUEST | ARTIFACT",
  "payload": { ... },
  "timestamp": "2026-11-03T01:50:00Z"
}
```
