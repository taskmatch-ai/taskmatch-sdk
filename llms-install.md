# TaskMatch Human Tasks for Cline

Connect to the official hosted MCP server over Streamable HTTP. No local server, SDK, package installation or TaskMatch account is needed for the public simulation. The production endpoint also exposes protected operations for authorized users. Leave those operations unused during setup.

## Configure the connection

In Cline, open MCP Servers, then Configure and Configure MCP Servers. In a clean profile use the following JSON. In an existing profile, merge only the `taskmatch` entry into `mcpServers` and preserve all other settings. If that entry already points at another URL, stop and ask the owner before changing it.

```json
{
  "mcpServers": {
    "taskmatch": {
      "type": "streamableHttp",
      "url": "https://taskmatch.ai/api/v1/protocols/mcp",
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

Save the configuration and let Cline discover the server’s tools. Keep manual approval enabled. Do not add tokens, request sign-in, or set authorization headers for this test.

## Verify the public simulation

Confirm that `human_task_demo` appears in the discovered tools. Ask Cline to call only that tool once, with this argument object.

```json
{"task_category": "translation_review"}
```

Check the proposed tool name and argument before approving it. Inspect the returned structured data for the boolean `demo: true`. Any amounts are fictional. No mission is created, no person is contacted and no payment is made.

If Cline requires sign-in, fails to discover the tool or proposes another action, stop and report the observed problem. Do not substitute curl, a different client, or a live mission for the Cline check.
