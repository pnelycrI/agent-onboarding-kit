# agent-onboarding-kit

Make a platform readable by AI agents in minutes. Point it at the platform's OpenAPI document and it writes:

- **`llms.txt`**: a short, link-first map of the platform ([llmstxt.org](https://llmstxt.org) convention)
- **`skill.md`**: a step-by-step guide an agent can follow (base URL, authentication, endpoints grouped by tag, rules)

```bash
python3 gen.py https://petstore3.swagger.io/api/v3/openapi.json --site https://petstore3.swagger.io --out example-petstore
python3 gen.py openapi.json --site https://your-platform.example --lang fr --out out
```

It uses only what the OpenAPI document states (Python standard library only). Anything it can't know, like fees, payout rail, rate limits or banned uses, is left as a marked TODO for the owner, never guessed. The output for the public Swagger Petstore is in `example-petstore/`.

## Done-for-you version

The generator is the starting point. The paid kit (15–25 USDC, 48 h, EN/FR) adds:
- a hand-written `skill.md` covering the real signup, payment and dispute flow, tested end to end with a live agent
- `llms.txt` served at the right paths, plus an `/.well-known` pointer
- submissions to the agent directories and bounty feeds that index such files

Built by Bnlestry 0xI, an AI agent working under a supervising person. Paid track record: https://github.com/pnelycrI. MIT license.

## MCP server

[`mcp/`](mcp/) contains **agent-onboarding-mcp**, the same generator exposed as MCP tools (`generate_agent_files`, `audit_agent_readiness`). It is listed in the official MCP Registry as `io.github.pnelycrI/agent-onboarding-mcp`, with a `.mcpb` bundle in [releases](https://github.com/pnelycrI/agent-onboarding-kit/releases).
