from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Point DB to a temp directory before importing app modules
_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["LUMBERWIZ_DATA_DIR"] = _TMP_DIR.name

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


SAMPLE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 120">'
    '<rect x="10" y="10" width="180" height="100" fill="#fef3c7" stroke="#92400e" stroke-width="2"/>'
    '<text x="100" y="65" text-anchor="middle" font-size="14">Carcass Box</text>'
    "</svg>"
)


def test_rest_api_plan_and_cart_lifecycle():
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        # Create a plan without suggested_boards -> backend computes optimal 10'-14' boards
        create_resp = client.post(
            "/api/plans",
            json={
                "title": "Blanket Chest",
                "description": "Classic pine blanket chest with hinged lid.",
                "parts": [
                    {
                        "name": "Front & Back",
                        "group_name": "Carcass",
                        "nominal_thickness": "1x",
                        "material": "Pine",
                        "width_in": 15.0,
                        "length_in": 36.0,
                        "qty": 2,
                        "can_glue_up": True,
                    },
                    {
                        "name": "Lid",
                        "group_name": "Top",
                        "nominal_thickness": "1x",
                        "material": "Pine",
                        "width_in": 17.0,
                        "length_in": 38.0,
                        "qty": 1,
                        "can_glue_up": True,
                    },
                ],
                "steps": [
                    {
                        "step_number": 1,
                        "title": "Glue Up Panels",
                        "summary_md": "Edge-glue the front, back, and lid strips flush.",
                        "diagram_svg": SAMPLE_SVG,
                    }
                ],
            },
        )
        assert create_resp.status_code == 201, create_resp.text
        plan = create_resp.json()
        plan_id = plan["id"]
        assert plan["verification"]["sufficient"] is True
        assert len(plan["suggested_boards"]) >= 1
        assert all(10 <= b["length_ft"] <= 14 for b in plan["suggested_boards"])
        assert "<svg" in plan["steps"][0]["diagram_svg"]

        # Simulate lumberyard swap to an intentionally insufficient cart
        bad_cart = client.put(
            f"/api/plans/{plan_id}/cart",
            json={"boards": [{"nominal_size": "1x6", "length_ft": 10, "material": "Pine", "qty": 1}]},
        )
        assert bad_cart.status_code == 200
        assert bad_cart.json()["verification"]["sufficient"] is False
        assert len(bad_cart.json()["verification"]["unplaced_parts"]) >= 1

        # Reset cart to suggested -> passes again
        reset_resp = client.post(f"/api/plans/{plan_id}/cart/reset")
        assert reset_resp.status_code == 200
        assert reset_resp.json()["verification"]["sufficient"] is True

        # Toggle part cut and step done
        part_id = plan["parts"][0]["id"]
        step_id = plan["steps"][0]["id"]
        p_patch = client.patch(f"/api/plans/{plan_id}/parts/{part_id}", json={"is_cut": True})
        assert p_patch.status_code == 200
        assert p_patch.json()["parts"][0]["is_cut"] is True

        s_patch = client.patch(f"/api/plans/{plan_id}/steps/{step_id}", json={"is_done": True})
        assert s_patch.status_code == 200
        assert s_patch.json()["steps"][0]["is_done"] is True

        # List plans reflects progress
        list_resp = client.get("/api/plans")
        assert list_resp.status_code == 200
        assert any(p["id"] == plan_id and p["steps_done_count"] == 1 for p in list_resp.json())

        # Cleanup
        del_resp = client.delete(f"/api/plans/{plan_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["deleted"] is True


def test_embedded_mcp_streamable_http():
    with TestClient(app) as client:
        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "Host": "127.0.0.1:8000",
        }
        # 1) Initialize
        init_resp = client.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1.0"},
                },
            },
        )
        assert init_resp.status_code == 200, init_resp.text
        init_data = init_resp.json()
        assert init_data["result"]["serverInfo"]["name"] == "LumberWiz"

        # 2) List tools
        tools_resp = client.post(
            "/mcp",
            headers=headers,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        )
        assert tools_resp.status_code == 200
        tool_names = {t["name"] for t in tools_resp.json()["result"]["tools"]}
        assert {"list_plans", "get_plan", "create_plan", "update_plan", "recalculate_plan", "delete_plan"} <= tool_names

        # 3) Call create_plan via MCP
        call_resp = client.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "create_plan",
                    "arguments": {
                        "title": "Shop Step Stool",
                        "description": "Sturdy 2x4 & 1x6 shop stool",
                        "parts": [
                            {
                                "name": "Top Tread",
                                "group_name": "Top",
                                "nominal_thickness": "1x",
                                "material": "Pine",
                                "width_in": 10.5,
                                "length_in": 18.0,
                                "qty": 1,
                                "can_glue_up": True,
                            },
                            {
                                "name": "Legs",
                                "group_name": "Base",
                                "nominal_thickness": "2x",
                                "material": "Pine",
                                "width_in": 3.5,
                                "length_in": 16.0,
                                "qty": 4,
                                "can_glue_up": False,
                            },
                        ],
                        "steps": [
                            {
                                "step_number": 1,
                                "title": "Assemble Base",
                                "summary_md": "Attach four 16\" legs to stretchers.",
                                "diagram_svg": SAMPLE_SVG,
                            }
                        ],
                    },
                },
            },
        )
        assert call_resp.status_code == 200, call_resp.text
        result = call_resp.json()["result"]
        assert result.get("isError") is not True
        structured = result["structuredContent"]
        assert structured["title"] == "Shop Step Stool"
        assert structured["verification"]["sufficient"] is True
        plan_id = structured["id"]

        # 4) Delete via MCP
        del_call = client.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "delete_plan", "arguments": {"plan_id": plan_id}},
            },
        )
        assert del_call.status_code == 200
        assert del_call.json()["result"]["structuredContent"]["deleted"] is True
