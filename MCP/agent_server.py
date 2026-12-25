from pathlib import Path
from datetime import datetime, timezone
from mcp.server import MCPServer

MCP_SERVER_NAME = "Customer Support Operations"
mcp = MCPServer(MCP_SERVER_NAME)
NOTES = Path(__file__).with_name("notes.txt")
TICKETS = Path(__file__).with_name("support_tickets.txt")

ORDERS = {
    "ORD-1001": {
        "customer": "Aarav",
        "item": "Wireless headphones",
        "status": "Out for delivery",
        "eta": "Today, 6:00 PM",
    },
    "ORD-1002": {
        "customer": "Meera",
        "item": "Smart watch",
        "status": "Delayed",
        "eta": "Tomorrow, 2:00 PM",
    },
    "ORD-1003": {
        "customer": "Rohan",
        "item": "USB-C charger",
        "status": "Delivered",
        "eta": "Delivered yesterday",
    },
}
TICKET_COUNTER = 100

@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b

@mcp.tool()
def add_note(text: str) -> str:
    """Save a short note."""
    with NOTES.open("a", encoding="utf-8") as f:
        f.write(text.replace("\n", " ") + "\n")
    return "Saved."

@mcp.tool()
def list_notes() -> str:
    """Return all saved notes."""
    return (NOTES.read_text(encoding="utf-8") if NOTES.exists() else "") or "No notes yet."

@mcp.tool()
def lookup_order(order_id: str) -> str:
    """Look up a customer's order status. Use order IDs such as ORD-1001."""
    order = ORDERS.get(order_id.upper())
    if not order:
        return f"Order {order_id.upper()} was not found."
    return (
        f"Order {order_id.upper()}: {order['status']}. "
        f"Item: {order['item']}. Customer: {order['customer']}. "
        f"Expected delivery: {order['eta']}."
    )

@mcp.tool()
def create_support_ticket(order_id: str, issue: str) -> str:
    """Create a support ticket for an order and a reported delivery or product issue."""
    global TICKET_COUNTER
    TICKET_COUNTER += 1
    ticket_id = f"TKT-{TICKET_COUNTER}"
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ticket = (
        f"{ticket_id}|order={order_id.upper()}|issue={issue}|"
        f"created={timestamp}|status=Open\n"
    )
    with TICKETS.open("a", encoding="utf-8") as f:
        f.write(ticket)
    return (
        f"Created {ticket_id} for {order_id.upper()}. "
        f"The issue is: {issue}. Status: Open."
    )

@mcp.tool()
def list_support_tickets() -> str:
    """List the support tickets created during this MCP session."""
    if not TICKETS.exists():
        return "No support tickets have been created."
    return TICKETS.read_text(encoding="utf-8").strip()

if __name__ == "__main__":
    mcp.run()  # stdio
