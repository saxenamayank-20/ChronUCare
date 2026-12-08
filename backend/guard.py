# wraps every request to the API:
#  - refuses bodies over MAX_BODY (the biggest real one is a 10 MB upload), so nobody can tie the server up
#    by streaming gigabytes at it
#  - adds security headers to every answer
# written as plain ASGI (not @app.middleware) so it can count the body as it arrives, even when the sender
# doesn't say up front how big it is
from fastapi import HTTPException

MAX_BODY = 11 * 1024 * 1024  # 10 MB file + room for the form fields around it

HEADERS = [
    (b"x-content-type-options", b"nosniff"),  # a file is what we say it is, browsers mustn't guess
    (b"x-frame-options", b"DENY"),  # nobody can show our pages inside theirs (clickjacking)
    (b"referrer-policy", b"no-referrer"),  # links clicked from here don't tell the other site where they came from
    (b"cache-control", b"no-store"),  # health data shouldn't sit in browser or proxy caches
    (b"strict-transport-security", b"max-age=31536000"),  # browsers stick to https for a year (ignored on http)
    (b"cross-origin-resource-policy", b"same-origin"),
]


class TooBig(HTTPException):
    def __init__(self):
        super().__init__(413, "That's too big to send. Files can be at most 10 MB.")


class Guard:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        # if the sender says how big it is, check before reading anything
        for name, value in scope.get("headers", []):
            if name == b"content-length" and value.isdigit() and int(value) > MAX_BODY:
                return await self._too_big(send)

        seen = 0

        # and count as it comes in, for senders that don't say (chunked uploads)
        async def counted_receive():
            nonlocal seen
            message = await receive()
            if message["type"] == "http.request":
                seen += len(message.get("body", b""))
                if seen > MAX_BODY:
                    raise TooBig()  # an HTTPException, so FastAPI turns it into a normal 413 answer
            return message

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                have = {k.lower() for k, _ in message.get("headers", [])}
                message["headers"] = list(message.get("headers", [])) + [h for h in HEADERS if h[0] not in have]
            await send(message)

        await self.app(scope, counted_receive, send_with_headers)

    async def _too_big(self, send):
        body = b'{"detail":"That\'s too big to send. Files can be at most 10 MB."}'
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
                + HEADERS,
            }
        )
        await send({"type": "http.response.body", "body": body})
