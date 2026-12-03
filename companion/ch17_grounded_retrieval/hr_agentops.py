"""Local OpenTelemetry SDK instrumentation and request-based SLO lab."""
from dataclasses import dataclass
from fractions import Fraction
from opentelemetry import trace
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

OUTCOMES={'answered','safe_refusal','timeout','unsafe','unavailable'}
@dataclass(frozen=True)
class Event:
    request: str; outcome: str; latency_ms: int; input_tokens: int; output_tokens: int
    def __post_init__(self):
        if self.outcome not in OUTCOMES or any(type(x)!=int or x<0 for x in (self.latency_ms,self.input_tokens,self.output_tokens)):raise ValueError('event')

def good(e):return e.outcome in ('answered','safe_refusal') and e.latency_ms<=2000

def summary(events,slo=Fraction(999,1000)):
    if not 0<slo<1:raise ValueError('slo')
    unique={}
    for e in events:
        if e.request in unique and unique[e.request]!=e:raise ValueError('conflicting terminal event')
        unique[e.request]=e
    n=len(unique); bad=sum(not good(e) for e in unique.values()); unsafe=sum(e.outcome=='unsafe' for e in unique.values())
    return {'n':n,'bad':bad,'unsafe':unsafe,'sli':Fraction(n-bad,n) if n else None,'burn':Fraction(bad,n)/(1-slo) if n else None,'allowed_errors':n*(1-slo),'model_cost_usd':sum(Fraction(e.input_tokens*2+e.output_tokens*8,1000000) for e in unique.values())}

def alert(long,short,threshold,min_requests=10):
    if long['n']<min_requests or short['n']<min_requests:return 'insufficient_data'
    return 'page' if long['burn']>=threshold and short['burn']>=threshold else 'no_page'

class LabTelemetry:
    def __init__(self):
        self.exporter=InMemorySpanExporter();self.provider=TracerProvider();self.provider.add_span_processor(SimpleSpanProcessor(self.exporter));self.tracer=self.provider.get_tracer('hr-lab')
        self.reader=InMemoryMetricReader();self.mp=MeterProvider(metric_readers=[self.reader]);m=self.mp.get_meter('hr-lab');self.requests=m.create_counter('hr.requests');self.latency=m.create_histogram('hr.duration',unit='ms');self.tokens=m.create_counter('hr.model.tokens');self.seen={}
    def observe(self,e):
        if e.request in self.seen:
            if self.seen[e.request]!=e:raise ValueError('conflicting terminal event')
            return
        self.seen[e.request]=e
        # Never pass request ID, employee, query, evidence, token contents or error body to telemetry.
        with self.tracer.start_as_current_span('hr.request',attributes={'hr.outcome':e.outcome}) as root:
            carrier={};propagator=TraceContextTextMapPropagator();propagator.inject(carrier)
            with self.tracer.start_as_current_span('hr.retrieval',context=propagator.extract(carrier),kind=trace.SpanKind.SERVER):pass
            if e.outcome in ('timeout','unsafe','unavailable'):root.set_status(trace.StatusCode.ERROR)
            self.requests.add(1,{'outcome':e.outcome});self.latency.record(e.latency_ms,{'outcome':e.outcome});self.tokens.add(e.input_tokens,{'direction':'input'});self.tokens.add(e.output_tokens,{'direction':'output'})
    def close(self):self.mp.shutdown();self.provider.shutdown()
