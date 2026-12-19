
import os
import hmac
import httpx
from mcp.server.fastmcp import FastMCP

AGNES_KEY = os.environ["AGNES_API_KEY"]
MCP_TOKEN = os.environ["MCP_ACCESS_TOKEN"]
BASE_URL = os.getenv(
    "AGNES_BASE_URL",
    "https://apihub.agnes-ai.com"
)

mcp = FastMCP("Agnes Roblox Video Generator")

def check_token(token):
    if not hmac.compare_digest(token, MCP_TOKEN):
        raise ValueError("Unauthorized access")

@mcp.tool()
async def generate_video(
    prompt: str,
    seconds: str = "10",
    size: str = "720P",
    aspect_ratio: str = "16:9"
) -> dict:
    """Generate a cinematic video using Agnes AI."""

    if not prompt.strip():
        raise ValueError("Prompt cannot be empty")

    if seconds not in ("4", "5", "6", "7", "8", "9", "10", "11", "12"):
        raise ValueError("Duration must be 4-12 seconds")

    if size not in ("720P", "1080P", "1K", "2K"):
        raise ValueError("Unsupported video size")

    payload = {
        "model": "agnes-video-2.5",
        "prompt": prompt,
        "seconds": seconds,
        "size": size,
        "aspect_ratio": aspect_ratio,
        "n": 1,
        "mode": "text"
    }

    headers = {
        "Authorization": f"Bearer {AGNES_KEY}",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            f"{BASE_URL}/v1/videos",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def check_video(video_id: str) -> dict:
    """Check Agnes video generation status and retrieve its URL."""

    headers = {
        "Authorization": f"Bearer {AGNES_KEY}"
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.get(
            f"{BASE_URL}/agnesapi",
            headers=headers,
            params={
                "video_id": video_id,
                "model_name": "agnes-video-2.5"
            }
        )
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def server_status() -> dict:
    """Check whether the Agnes MCP server is running."""

    return {
        "status": "online",
        "service": "Agnes Roblox Video Generator"
    }


# Protect the public MCP endpoint with a private bearer token.
mcp_app = mcp.streamable_http_app()

async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"] == "/mcp":
        headers = dict(scope.get("headers", []))
        supplied = headers.get(b"authorization", b"").decode()

        expected = f"Bearer {MCP_TOKEN}"

        if not hmac.compare_digest(supplied, expected):
            await send({
                "type": "http.response.start",
                "status": 401,
                "headers": [(b"content-type", b"text/plain")]
            })
            await send({
                "type": "http.response.body",
                "body": b"Unauthorized"
            })
            return

    await mcp_app(scope, receive, send)
