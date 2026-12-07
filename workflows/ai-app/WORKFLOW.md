# Workflow: ai-app

1. Define business process, expected input/output, success metrics, privacy and human fallback.
2. Identify trust boundaries, model/tool usage and permissions. Use fixtures first; prefer deterministic logic where sufficient.
3. Build a small working vertical slice with validation, retries, timeouts, structured output and cost caps where relevant.
4. Test normal, malformed, duplicate, unauthorized, prompt-injected and tool-failure inputs. Mock production integrations.
5. Run project tests; assess a representative set of cases against explicit criteria and separate observed metrics from assumptions.
6. Document operation, limits, cost assumptions, monitoring, rollback and approval boundaries.
