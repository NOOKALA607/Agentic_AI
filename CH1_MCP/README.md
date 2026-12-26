## Before MCP

Before a common protocol such as MCP was used, an AI application typically needed custom integration code for each external service. The developer had to learn each service's API and connect it to the application or model themselves. This was possible and often worked well, but integrations differed from service to service.

### Typical request flow

1. A user asks the application to do something, such as look up an order.
2. The application-specific code decides which service to contact.
3. The integration builds that service's HTTP request: endpoint, method, headers, authentication, and request body.
4. The service processes the request and returns a response.
5. The integration parses the response, handles errors, and converts the result into a format the application or AI model can use.

For multiple services, these steps were repeated with each service's own API conventions. The diagram shows one application maintaining separate logic for separate APIs:

![Before MCP: custom client logic connecting directly to separate service APIs](./Before_MCP.png)

### Common drawbacks and how MCP helps

These are common integration challenges, not problems every application necessarily has:

| Before MCP: common drawback | How MCP helps | What MCP does not solve |
|---|---|---|
| **Point-to-point integration growth:** Each AI host may need custom code for each service it connects to. | A host can use one MCP client implementation to connect to multiple MCP servers; compatible hosts can reuse the same server. | A service still needs an MCP server or adapter, and clients may support different protocol features. |
| **Hard-coded tool lists and arguments:** The host must know each action and its required inputs in advance. | Servers can expose tools and schemas for clients to discover at runtime. | The server must expose accurate descriptions and schemas; discovery does not guarantee that a model will use a tool correctly. |
| **Tight coupling to API details:** The host may contain vendor-specific URLs, request formats, and response parsing. | The MCP server can keep that service-specific code behind a common interface. | The server still calls the underlying API, and API changes can still require server updates. |
| **Different request, response, and error formats:** Integrations need custom translation code. | MCP defines common protocol messages and result/error structures between client and server. | The server must translate the service's data and errors; MCP does not create a shared business meaning for different services' data. |
| **Repeated work to share context:** Apps may build separate ways to provide data and reusable prompt templates. | MCP includes standard primitives for tools, resources, and prompts where a server and client support them. | These capabilities must be implemented and exposed; clients decide how to use them, and the model still needs relevant context. |
| **Provider-specific model tool formats:** Each model API can represent tool declarations and calls differently. | The host can translate a model's tool request into an MCP tool call. | MCP standardizes host-to-server communication, not model APIs or model behavior; the host may still need provider-specific code. |
| **Authentication and permissions vary by integration.** | MCP has authorization guidance for supported remote-server setups. | MCP does not automatically secure a server or grant safe permissions. Configure credentials and least privilege, validate inputs, and require confirmation for sensitive actions as appropriate. |
| **Operations are difficult to standardize:** Teams must diagnose failures across custom integrations. | A consistent protocol boundary can make client/server behavior easier to reason about. | MCP does not provide monitoring, retries, uptime, or auditing automatically. The host, server, and underlying service can still fail. |
| **Extra latency and failure points:** Direct integrations already depend on the network and service. | MCP gives the host a reusable connection path rather than a separate client implementation for every API. | MCP can add a server hop; it does not guarantee lower latency or higher availability. |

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

MCP is a standard connection layer, not an automatic integration or agent. The host/model still decides what to do, and each MCP server still needs to implement and maintain its connection to the service. Review the [official MCP introduction](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro) and [security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) when building or operating MCP integrations.

