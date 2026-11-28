import json
from mcp.server.fastmcp import FastMCP
from maintidoc import mcp_logic

mcp = FastMCP("maintenance")


def _groups(user_groups):
    return [g for g in user_groups.split(",") if g]


@mcp.tool()
def get_equipment_history(user_id: str, user_groups: str, equipment_id: str) -> str:
    """Historique des interventions d'un equipement (groupes separes par des virgules)."""
    return json.dumps(mcp_logic.history(user_id, _groups(user_groups), equipment_id), ensure_ascii=False)


@mcp.tool()
def get_open_tickets(user_id: str, user_groups: str, equipment_id: str) -> str:
    """Tickets ouverts pour un equipement."""
    return json.dumps(mcp_logic.open_tickets(user_id, _groups(user_groups), equipment_id), ensure_ascii=False)


@mcp.tool()
def create_ticket(user_id: str, user_groups: str, equipment_id: str, title: str,
                  description: str, approval_token: str, idempotency_key: str) -> str:
    """Cree un ticket. Refuse sans jeton d'approbation valide lie au contenu exact."""
    return json.dumps(mcp_logic.create_ticket(
        user_id, _groups(user_groups), equipment_id, title, description,
        approval_token, idempotency_key), ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
