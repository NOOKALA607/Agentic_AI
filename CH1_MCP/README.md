## Before MCP

Before MCP provided a common protocol for AI applications to discover tools, each application generally needed custom integration code for every external service it wanted to use. The application developer had to know each service's API and build the connection themselves.

### Typical request flow

1. A user asks the application to do something, such as look up an order.
2. The application-specific code decides which service to contact.
3. The integration builds that service's HTTP request: endpoint, method, headers, authentication, and request body.
4. The service processes the request and returns a response.
5. The integration parses the response, handles errors, and converts the result into a format the application or AI model can use.

For multiple services, these steps were repeated with each service's own API conventions. The diagram shows one application maintaining separate logic for separate APIs:

![Before MCP: custom client logic connecting directly to separate service APIs](./Before_MCP.png)

### Drawbacks

This approach works, but each integration creates code that must be built and maintained:

- **Repeated implementation:** Every service can require its own request construction, authentication, response parsing, and error handling.
- **Brittle when APIs change:** An endpoint, API version, or response-schema change can require updates to the application integration.
- **Different conventions:** Services may use different authentication schemes, parameter formats, and error responses, so integration code is not easily reusable.
- **Harder to scale and maintain:** Adding services adds more custom code and more integration paths to test.
- **No common tool discovery:** An AI application needs its own mapping from model-selected actions to service APIs; there is no shared MCP tool catalogue and schema exchange.

The second image summarizes examples of changes that can require integration updates:

![Drawbacks of maintaining separate API integrations](./Before_MCP_DrawBacks.png)




## After MCP

![After MCP: an AI application connects through MCP servers that expose tools for existing service APIs](./After_MCP.png)

The AI application (the **host**) uses an MCP client to connect to MCP servers. Each server exposes tools and their input schemas using the same protocol, while handling the service-specific API calls behind those tools.

### Typical request flow

1. The host connects to an MCP server and asks which tools are available.
2. The server returns tool names, descriptions, and input schemas.
3. The host gives those tool definitions to the AI model along with the user's request.
4. If the model selects a tool, the host's MCP client sends the tool name and arguments to the server.
5. The server calls the existing service API, then returns its result over MCP.
6. The host gives the result back to the model, which can respond to the user.

### How MCP helps

- **A consistent connection pattern:** MCP hosts and servers use a common protocol, reducing the need to build a different client-to-service connection for every pairing.
- **Discoverable tools:** The host can learn a server's available tools and expected inputs instead of hard-coding that information into each client.
- **Clear separation:** The MCP server contains the service-specific integration; the host communicates through MCP and does not need to construct that service's API requests itself.
- **Easier to extend:** A host can connect to additional MCP servers and discover their tools without redesigning its entire integration layer.

MCP does not eliminate service-specific code: an MCP server still needs to connect to the underlying API, and changes to that API may still require server updates. MCP standardizes the connection between the AI application and the server; it does not replace the service's API or remove the need for appropriate authentication and permissions.

for Official Documentation --> https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro

