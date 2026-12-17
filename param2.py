"""Param 2 Embedding client.

This is the ONLY file in the project that calls an AI model. Every embedding
request the product makes goes through embed_documents() or embed_queries().
Keeping it in one file makes the "Param 2 Embedding is the only model used"
rule auditable: grep for `requests.post` and you should find exactly one.

Model contract (from the Param2-Embedding-1.4B model card):
  - OpenAI-style POST /v1/embeddings
  - fields: input (list[str]), instruction (optional), dimensions (optional int)
  - QUERIES take an instruction; DOCUMENTS take none. This asymmetry matters.
  - output is L2-normalised, so similarity is a plain dot product
  - native 2048 dims, truncatable to 1024 / 512 / 256
  - max sequence length 2048 tokens
"""

import json
import os
import time
import urllib.parse

import numpy as np
import requests

QUERY_INSTRUCTION = "Retrieve text based on user query."

_CALL_LOG = []


class _Unsupported(Exception):
    """The server rejected this request shape; try a simpler one."""


class AuthError(Exception):
    """The server rejected the credentials. Trying other shapes will not help."""


def _load_env(path=".env"):
    """Minimal .env reader so we don't need python-dotenv."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_load_env()


class Param2Client:
    def __init__(self, base_url=None, api_key=None, model=None,
                 dimensions=None, batch_size=32, timeout=60, backend="param2"):
        self.base_url = (base_url or os.environ.get("PARAM2_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("PARAM2_API_KEY", "")
        self.model = model or os.environ.get("PARAM2_MODEL", "param2-embedding")
        self.dimensions = int(dimensions or os.environ.get("PARAM2_DIMENSIONS", 1024))
        self.batch_size = batch_size
        self.timeout = timeout
        self.backend = backend
        self.mode = None  # request-shape rung, discovered on first call
        if backend == "param2" and not self.base_url:
            raise RuntimeError(
                "PARAM2_BASE_URL is not set. Copy .env.example to .env and fill in "
                "the endpoint from your Embeddathon access email."
            )

    @property
    def endpoint(self):
        if self.base_url.endswith("/v1/embeddings"):
            return self.base_url
        if self.base_url.endswith("/v1"):
            return self.base_url + "/embeddings"
        return urllib.parse.urljoin(self.base_url + "/", "v1/embeddings")

    def _payload(self, texts, instruction, mode):
        """Build a request body for one rung of the compatibility ladder.

        mode A: server takes `instruction` and `dimensions` as fields.
        mode B: server takes `dimensions` only; instruction is prefixed into
                the text as "<instruction>: " per the model card's input format.
        mode C: server takes neither; instruction prefixed, native dimensions.
        """
        if mode == "A":
            body = {"input": texts, "model": self.model,
                    "dimensions": self.dimensions}
            if instruction:
                body["instruction"] = instruction
            return body
        prefixed = [instruction + ": " + t for t in texts] if instruction else texts
        body = {"input": prefixed, "model": self.model}
        if mode == "B":
            body["dimensions"] = self.dimensions
        return body

    def _post(self, texts, instruction):
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key

        if self.mode is None:
            last_shape_error = ""
            for candidate in ("A", "B", "C"):
                try:
                    out = self._attempt(texts, instruction, candidate, headers)
                except _Unsupported as exc:
                    last_shape_error = str(exc)
                    continue
                self.mode = candidate
                return out
            raise RuntimeError(
                "The server rejected every request shape tried (A/B/C). "
                "Last response was: %s\nCheck PARAM2_MODEL and the curl "
                "example in the console against param2.py." % last_shape_error
            )
        return self._attempt(texts, instruction, self.mode, headers)

    def _attempt(self, texts, instruction, mode, headers):
        payload = self._payload(texts, instruction, mode)

        last_error = None
        for attempt in range(5):
            started = time.time()
            try:
                response = requests.post(self.endpoint, json=payload,
                                         headers=headers, timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = str(exc)
                time.sleep(2 ** attempt)
                continue
            elapsed = time.time() - started
            # Log counts and latency only. Never the key, never the text.
            _CALL_LOG.append({
                "n": len(texts),
                "instruction": bool(instruction),
                "dims": self.dimensions,
                "mode": mode,
                "status": response.status_code,
                "ms": round(elapsed * 1000),
            })
            if response.status_code == 200:
                data = response.json()["data"]
                data.sort(key=lambda row: row.get("index", 0))
                return [row["embedding"] for row in data]
            if response.status_code in (429, 500, 502, 503, 504):
                last_error = "HTTP %s: %s" % (response.status_code, response.text[:200])
                time.sleep(2 ** attempt)
                continue
            if response.status_code in (401, 403):
                raise AuthError(
                    "HTTP %s from %s -- the key was rejected. Check "
                    "PARAM2_API_KEY in .env is the real key (and that you saved "
                    "the file), and that it has not been revoked by generating "
                    "a replacement in the console."
                    % (response.status_code, self.endpoint))
            if 400 <= response.status_code < 500:
                raise _Unsupported("HTTP %s: %s"
                                   % (response.status_code, response.text[:300]))
            raise RuntimeError("Param 2 API error %s: %s"
                               % (response.status_code, response.text[:500]))
        raise RuntimeError("Param 2 API unreachable after 5 attempts: %s" % last_error)

    def _stub(self, texts, instruction):
        """Deterministic fake vectors for offline plumbing tests.

        NOT Param 2. Results produced with backend='stub' are meaningless and
        must never be reported as Param 2 results.
        """
        import hashlib
        out = []
        for text in texts:
            tokens = text.lower().split()
            vec = np.zeros(self.dimensions, dtype=np.float32)
            for token in tokens:
                digest = hashlib.sha256(token.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "big") % self.dimensions
                vec[idx] += 1.0
            norm = np.linalg.norm(vec)
            out.append((vec / norm if norm else vec).tolist())
        return out

    def _embed(self, texts, instruction):
        if isinstance(texts, str):
            texts = [texts]
        vectors = []
        for start in range(0, len(texts), self.batch_size):
            chunk = texts[start:start + self.batch_size]
            fn = self._stub if self.backend == "stub" else self._post
            vectors.extend(fn(chunk, instruction))
        arr = np.asarray(vectors, dtype=np.float32)
        # The model returns L2-normalised vectors. Re-normalise anyway: truncating
        # dimensions server-side should handle it, but a defensive normalise makes
        # the dot product a true cosine no matter what comes back.
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return arr / norms

    def embed_documents(self, texts):
        """Embed passages. No instruction, per the model card."""
        return self._embed(texts, None)

    def embed_queries(self, texts, instruction=QUERY_INSTRUCTION):
        """Embed queries. Instruction is attended to but not pooled."""
        return self._embed(texts, instruction)


def call_log():
    return list(_CALL_LOG)


def save_call_log(path="index/call_log.json"):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(_CALL_LOG, fh, indent=2)
