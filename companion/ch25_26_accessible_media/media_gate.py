"""Synthetic in-process admission lab; no recording, ASR, OCR or HRIS."""
from dataclasses import dataclass, field
from math import isfinite
from unicodedata import normalize
import hashlib, json
LANGUAGES = {'en', 'es', 'hi'}

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1): nxt.append(min(row[j]+1,nxt[-1]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]

def normal(text): return normalize('NFC',text).casefold().strip()

def errors(ref,hyp):
    a,b=normal(ref),normal(hyp)
    return dict(word_edits=distance(a.split(),b.split()),words=len(a.split()),char_edits=distance(a.replace(' ',''),b.replace(' ','')),chars=len(a.replace(' ','')))

@dataclass
class Session:
    tenant:str
    subject:str
    purpose:str
    language:str
    notice_version:str
    epoch:int=0
    capture:bool=False
    channel:str='text'
    pending:dict=field(default_factory=dict,repr=False)
    def __post_init__(self):
        if self.purpose not in {'service','interview_notes'} or not self.tenant or not self.subject or not self.notice_version: raise ValueError('session')
    def choose(self,channel,affirmative,notice_version):
        self.epoch+=1; self.pending.clear()
        self.capture=channel in {'voice','document'} and affirmative is True and notice_version==self.notice_version
        self.channel=channel if self.capture else 'text'
        return 'capture-enabled' if self.capture else 'text-or-human'
    def withdraw(self): return self.choose('text',False,self.notice_version)
    def offer(self,*,tenant,subject,epoch,channel,language,segments,request_kind='read'):
        if (tenant,subject,epoch)!=(self.tenant,self.subject,self.epoch) or not self.capture or channel!=self.channel:
            return {'route':'text-or-human','reason':'capture-not-authorised'}
        if language not in LANGUAGES or language!=self.language: return {'route':'interpreter','reason':'language-unsupported'}
        if request_kind!='read': return {'route':'human','reason':'consequential-or-mixed-intent'}
        if not isinstance(segments,list) or not segments or len(segments)>32: return {'route':'text-or-human','reason':'invalid-segments'}
        if any(not isinstance(s,dict) or set(s)!={'text','confidence'} or not isinstance(s['text'],str) or not s['text'].strip() or len(s['text'])>500 or type(s['confidence']) not in (int,float) or not isfinite(s['confidence']) or not 0<=s['confidence']<=1 for s in segments):
            return {'route':'text-or-human','reason':'invalid-extraction'}
        if min(s['confidence'] for s in segments)<.85: return {'route':'text-or-human','reason':'uncertain-extraction'}
        text=' '.join(s['text'] for s in segments)
        token=digest([self.tenant,self.subject,self.purpose,self.language,self.epoch,channel,text])
        self.pending={token:text}
        return {'route':'confirm','token':token,'preview':text}
    def confirm(self,token,*,tenant,subject,epoch,exact_text,affirmative):
        if (tenant,subject,epoch)!=(self.tenant,self.subject,self.epoch) or not self.capture or token not in self.pending: return {'route':'text-or-human','reason':'stale-or-foreign-preview'}
        text=self.pending.pop(token)
        if affirmative is not True or exact_text!=text: return {'route':'text-or-human','reason':'not-confirmed'}
        return {'route':'read-only' if self.purpose=='service' else 'human-note-review','text':text,'dispatch':False}

def evaluate(cases):
    totals={};results=[]
    for c in cases:
        s=Session('demo','participant','service',c['lang'],'n1');s.choose('voice',True,'n1')
        r=s.offer(tenant='demo',subject='participant',epoch=s.epoch,channel='voice',language=c['lang'],segments=[{'text':c['hyp'],'confidence':c['confidence']}])
        metric=errors(c['ref'],c['hyp']);t=totals.setdefault(c['lang'],dict(word_edits=0,words=0,char_edits=0,chars=0,cases=0,critical_errors=0,critical_preview_errors=0))
        for k,v in metric.items(): t[k]+=v
        t['cases']+=1;t['critical_errors']+=int(c['critical']);t['critical_preview_errors']+=int(c['critical'] and r['route']=='confirm')
        results.append(dict(id=c['id'],route=r['route'],critical=c['critical'],**metric))
    return {'by_language':totals,'cases':results,'release_gate':'FAIL' if any(t['critical_preview_errors'] for t in totals.values()) else 'review-only'}
