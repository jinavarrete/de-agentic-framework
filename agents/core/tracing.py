"""Local OTLP JSON spans. Attribute vocabulary pinned to semconv 0.66b3."""

import base64
import json
from pathlib import Path
from typing import Any

from google.protobuf.json_format import MessageToDict
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON


def _hex_ids(payload: dict[str, Any]) -> None:
    for resource in payload["resourceSpans"]:
        for scope in resource["scopeSpans"]:
            for span in scope["spans"]:
                for key in ("traceId", "spanId", "parentSpanId"):
                    if key in span:
                        span[key] = base64.b64decode(span[key]).hex()


def _line(span: ReadableSpan) -> str:
    payload = MessageToDict(encode_spans([span]), use_integers_for_enums=True)
    _hex_ids(payload)
    return json.dumps(payload, separators=(",", ":"))


class Trace:
    """Private provider without ambient resource attributes or remote exporters."""

    def __init__(self, folder: Path, run: str):
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / f"{run}.jsonl"
        self.provider = TracerProvider(
            resource=Resource({"service.name": "olist-investigator"}),
            sampler=ALWAYS_ON,
            shutdown_on_exit=False,
        )
        self.exporter = InMemorySpanExporter()
        self.provider.add_span_processor(SimpleSpanProcessor(self.exporter))
        self.tracer = self.provider.get_tracer("agents.core", "0.3")

    def write(self) -> None:
        """Write one OTLP export per line, without prompts or provider exceptions."""
        try:
            with self.path.open("x", encoding="utf8", newline="\n") as stream:
                for span in self.exporter.get_finished_spans():
                    stream.write(_line(span) + "\n")
        finally:
            self.provider.shutdown()
