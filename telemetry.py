"""OpenTelemetry setup: one span per agent step, LLM call and policy check.

TRACE_EXPORT=console  -> print spans to the terminal
TRACE_EXPORT=otlp     -> send to an OTLP endpoint (e.g. Jaeger on http://localhost:4318)
unset                 -> tracing on, nothing exported (quiet for evals)
"""
import os

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (BatchSpanProcessor, ConsoleSpanExporter,
                                            SimpleSpanProcessor)


def setup_tracing(service_name: str = "governed-fraud-agents"):
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    mode = os.getenv("TRACE_EXPORT", "")
    if mode == "console":
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    elif mode == "otlp":
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")))
    trace.set_tracer_provider(provider)
    return trace.get_tracer(service_name)
