import {
  CopilotRuntime,
  createCopilotEndpoint,
  InMemoryAgentRunner,
} from "@copilotkit/runtime/v2";
import { LangGraphHttpAgent } from "@copilotkit/runtime/langgraph";
import { handle } from "hono/vercel";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

const runtime = new CopilotRuntime({
  agents: {
    // Keys must match the frontend: `agent` prop on <CopilotKit> / agentId in useAgent.
    default: new LangGraphHttpAgent({ url: `${AGENT_URL}/agent` }),
    report_agent: new LangGraphHttpAgent({ url: `${AGENT_URL}/report-agent` }),
  },
  runner: new InMemoryAgentRunner(),
});

const app = createCopilotEndpoint({ runtime, basePath: "/api/copilotkit" });

export const GET = handle(app);
export const POST = handle(app);
export const PATCH = handle(app);
export const DELETE = handle(app);
