import base64
import json
import mimetypes
import os
import urllib.request
import logging

from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


SCOREBOARD_SCHEMA = {
    "type": "object",
    "properties": {
        "players": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "team": {"type": "string"},
                    "name": {"type": "string"},
                    "kills": {"type": "string", "description": "Kills count; use '?' if unreadable"},
                    "deaths": {"type": "string", "description": "Deaths count; use '?' if unreadable"},
                    "assists": {"type": "string", "description": "Assists count; use '?' if unreadable"},
                    "score": {"type": "string", "description": "Player score; use '?' if unreadable"},
                },
                "required": ["team", "name", "kills", "deaths", "assists", "score"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["players"],
    "additionalProperties": False,
}


def _get_provider_config():
    return {
        "provider": os.getenv("FILE_RECOGNITION_PROVIDER", "tesseract").strip().lower(),
        "api_format": os.getenv("AI_API_FORMAT", "ollama").strip().lower(),
        "base_url": os.getenv(
            "AI_BASE_URL",
            "http://host.docker.internal:11434",
        ).rstrip("/"),
        "model": os.getenv("AI_MODEL", "qwen3-vl:8b-instruct"),
        "api_key": os.getenv("AI_API_KEY", ""),
        "timeout": float(os.getenv("AI_TIMEOUT_SECONDS", "120")),
    }


def _image_base64(image_path):
    try:
        with Image.open(image_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            width, height = image.size
            max_dimension = int(os.getenv("AI_IMAGE_MAX_DIMENSION", "2400"))
            if max(width, height) > max_dimension:
                scale = max_dimension / max(width, height)
                image = image.resize(
                    (max(1, int(width * scale)), max(1, int(height * scale))),
                    Image.Resampling.LANCZOS,
                )

            import io

            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=92, optimize=True)
            image_data = buffer.getvalue()
            content_type = "image/jpeg"
    except (OSError, ValueError):
        with open(image_path, "rb") as image_file:
            image_data = image_file.read()
        content_type = mimetypes.guess_type(image_path)[0] or "application/octet-stream"
    return image_data, content_type, base64.b64encode(image_data).decode("ascii")


def _extract_json(content):
    content = (content or "").strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:].strip()
    start = content.find("{")
    array_start = content.find("[")
    if start == -1 and array_start == -1:
        return None
    if array_start != -1 and (start == -1 or array_start < start):
        start = array_start
        opener, closer = "[", "]"
    else:
        opener, closer = "{", "}"

    end = content.rfind(closer)
    if end <= start:
        return None
    try:
        return json.loads(content[start:end + 1])
    except json.JSONDecodeError:
        return None


def _endpoint(config):
    base_url = config["base_url"]
    api_format = config["api_format"]
    if api_format == "ollama":
        if base_url.endswith("/api/chat"):
            return base_url
        return base_url.rstrip("/").removesuffix("/api") + "/api/chat"
    if base_url.endswith("/chat/completions"):
        return base_url
    return base_url.rstrip("/") + "/chat/completions"


def _build_payload(config, prompt, encoded_image, content_type="image/jpeg"):
    if config["api_format"] == "ollama":
        return {
            "model": config["model"],
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [encoded_image],
                }
            ],
            "stream": False,
            "format": SCOREBOARD_SCHEMA,
            "options": {
                "temperature": 0,
                "num_ctx": 8192,
                "num_predict": 4000,
            },
        }
    return {
        "model": config["model"],
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{content_type};base64,{encoded_image}",
                        },
                    },
                ],
            }
        ],
        "temperature": 0,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "rainbow_six_scoreboard",
                "strict": True,
                "schema": SCOREBOARD_SCHEMA,
            },
        },
    }


def _post_json(config, payload):
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if config["api_key"]:
        headers["Authorization"] = f"Bearer {config['api_key']}"

    request = urllib.request.Request(
        _endpoint(config),
        data=body,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=config["timeout"]) as response:
        return json.loads(response.read().decode("utf-8"))


def _response_content(config, response):
    if config["api_format"] == "ollama":
        message = response.get("message") or {}
        return message.get("content", "")
    choices = response.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return message.get("content", "")


def recognize_json(image_path, prompt):
    config = _get_provider_config()
    if config["provider"] not in ("qwen", "vision", "ai"):
        raise ValueError("FILE_RECOGNITION_PROVIDER is not an AI provider")

    _, content_type, encoded_image = _image_base64(image_path)
    payload = _build_payload(config, prompt, encoded_image, content_type)
    response = _post_json(config, payload)
    content = _response_content(config, response)
    result = _extract_json(content)
    if result is None:
        if config["api_format"] == "ollama":
            done_reason = response.get("done_reason") or response.get("done") or "unknown"
        else:
            done_reason = "unknown"
            choices = response.get("choices") or []
            if choices:
                done_reason = choices[0].get("finish_reason") or "unknown"
        reply_start = (content or "").strip().replace("\n", " ")[:200]
        raise ValueError(
            f"AI provider returned invalid JSON "
            f"(done_reason={done_reason!r}, reply_start={reply_start!r})"
        )
    logger.warning(
        "AI recognition completed using provider=%s model=%s",
        config["provider"],
        config["model"],
    )
    return result
