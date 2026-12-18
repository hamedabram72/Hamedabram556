import os, hmac
import httpx
from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse

mcp = FastMCP("Connectix AI Manager", stateless_http=True, json_response=True)
BASE = "https://seller-api.connectix.vip/externel/v1"

async def request(path, params=None):
    token = os.environ.get("CONNECTIX_API_TOKEN")
    if not token:
        return {"error": "Connectix token not configured"}
    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
        response = await client.get(BASE + path, params=params, headers={"Authorization": "Bearer " + token, "Accept": "application/json"})
        if response.status_code != 200:
            return {"error": "Upstream request failed", "status": response.status_code}
        return response.json()

@mcp.tool()
async def listClients(page: int = 1, recordPerPage: int = 20, username: str = "", name: str = "") -> dict:
    """List seller-owned clients."""
    return await request("/clients", {"page": max(1,page), "recordPerPage": min(100,max(1,recordPerPage)), **({"username":username} if username else {}), **({"name":name} if name else {})})

@mcp.tool()
async def getSellerBalance() -> dict:
    """Read seller balance in toman."""
    return await request("/seller/balance")

@mcp.tool()
async def listPlans() -> dict:
    """Read plan catalog."""
    return await request("/plans")

@mcp.tool()
async def getPlanOptions() -> dict:
    """Read available plan options."""
    return await request("/plans/options")

@mcp.tool()
async def listCoupons() -> dict:
    """Read coupon catalog."""
    return await request("/coupons")

inner = mcp.streamable_http_app()

async def app(scope, receive, send):
    if scope["type"] == "http":
        if scope["path"] == "/healthz":
            await JSONResponse({"status":"ok"})(scope,receive,send)
            return
        secret = os.environ.get("MCP_ACCESS_TOKEN", "")
        supplied = dict(scope["headers"]).get(b"authorization", b"")
        if not secret or not hmac.compare_digest(supplied, ("Bearer "+secret).encode()):
            await JSONResponse({"error":"Unauthorized"},status_code=401)(scope,receive,send)
            return
    await inner(scope,receive,send)
