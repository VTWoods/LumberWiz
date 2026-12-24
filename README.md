# LumberWiz

A mobile-first woodworking plan viewer and lumberyard cut-list verifier for dimensional lumber projects, complete with an embedded Model Context Protocol (MCP) server for AI-assisted plan creation.

## Features

- **Plan Tab**: View multiple woodworking plans, switch between them, track cut parts and completed steps with interactive checklists, edit/add/delete parts on the fly, and inspect zoomable inline SVG assembly diagrams (plus optional uploaded step images).
- **Dimensional Lumber Cut-List & Panel Glue-Up Solver**:
  - Maps nominal dimensional lumber (`1x2`–`1x12`, `2x2`–`2x12`) to real actual thicknesses and widths.
  - Supports crosscutting, lengthwise ripping of wider boards into narrower parts, and automatic strip decomposition for edge-glued wide panels and lids.
  - Groups parts and boards by nominal thickness and material/species (e.g., `Pine`, `Cedar`, `Treated`, or `General`).
  - Automatically suggests optimal initial boards between **10 ft and 14 ft** (configurable).
- **Lumber Tab (Lumberyard Cart Verifier)**:
  - Edit your intended board shopping cart (change widths, lengths, quantities, or add/remove rows) while standing in the lumberyard aisle.
  - Tap **Recalculate** to verify **PASS / FAIL** coverage against the entire plan, see any exact missing parts or panel strips, and inspect interactive 2D cut diagrams for every board.
  - Enforces a configurable minimum end-waste margin (**2" total leftover length per board** by default) plus saw kerf (**1/8"** by default) and displays per-board end waste and total area waste percentages.
- **Embedded MCP Server (`/mcp`)**:
  - Exposes a stateless Streamable HTTP MCP endpoint at `/mcp` so MCP-compatible AI assistants can create, inspect, update, and verify woodworking plans directly.

## Quick Start

### Container (Docker / Podman)

```bash
cp .env.example .env
docker build -t lumberwiz:latest .
docker run --rm -p 127.0.0.1:8000:8000 -v "$(pwd)/data:/data" --env-file .env lumberwiz:latest
```

Then open `http://127.0.0.1:8000`.

### Local Development

**Backend:**
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Run Backend Tests:**
```bash
cd backend
.venv/bin/pytest
```

## MCP Endpoint

Point any Streamable HTTP MCP client at:

```json
{
  "mcpServers": {
    "lumberwiz": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

Available MCP tools:
- `list_plans`
- `get_plan`
- `create_plan`
- `update_plan`
- `recalculate_plan`
- `delete_plan`

## License

Copyright (C) 2026 Mike Woods

LumberWiz is licensed under the **GNU Affero General Public License v3.0 (`AGPL-3.0-only`)**. See [LICENSE](LICENSE) for the full text.
