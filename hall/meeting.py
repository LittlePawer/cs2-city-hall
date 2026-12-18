"""Connect the built-in mayor tool stream to the council."""
import json
from council import as_dict, DIRECTIVE
from departments import MONITOR
from projects import adapt

class PublicOutput:
    """Reassemble only public tool names, arguments and explicitly marked mayor resolutions."""
    def __init__(self):
        self.baseline=None
        self.calls={}
        self.content=[]
        self.finished=False

    def add(self,chunk):
        for choice in chunk.get('choices',[]):
            if choice.get('index',0)!=0:
                continue
            delta=choice.get('delta') or choice.get('message') or {}
            if isinstance(delta.get('content'),str):
                self.content.append(delta['content'])
            for n,part in enumerate(delta.get('tool_calls') or []):
                call=self.calls.setdefault(part.get('index',n),dict(id='',name='',args=''))
                f=part.get('function') or {}
                call['id']=part.get('id') or call['id']
                call['name']+=f.get('name') or ''
                if len(call['args'])<4096:
                    call['args']+=f.get('arguments') or ''
            if choice.get('finish_reason') in ('stop','tool_calls'):
                self.finished=True

    def publish(self,hall,owner):
        if not self.finished:
            return
        hall.decide(owner,''.join(self.content))
        for c in self.calls.values():
            args=as_dict(c['args'])
            if c['name']=='set_simulation' and args.get('action')=='advance':
                hall.convene(owner,c['id'],args.get('hours',1),self.baseline)
                break


def collapse_retries(messages):
    """Coalesce identical, unanswered automatic jobs only in the model-facing copy."""
    seen=set()
    keep=[]
    for msg in reversed(messages):
        if msg.get('role')!='user':
            seen.clear()
        else:
            text=msg.get('content')
            if isinstance(text,list) and len(text)==1 and isinstance(text[0],dict) and text[0].get('type')=='text':
                text=text[0].get('text')
            if (isinstance(text,str) and text.startswith('Continue managing AIRI-Council. Choose the next short stage yourself.')
                    and 'Choose one measurable goal.' in text and 'Keep the clock paused for planning.' in text
                    and text.endswith('The next assignment will arrive automatically. Do not ask for confirmation.')):
                key=json.dumps(msg,sort_keys=True,ensure_ascii=False)
                if key in seen:continue
                seen.add(key)
        keep.append(msg)
    return keep[::-1]


def annotate(data,hall,owner,read_lots=None,baseline=None):
    """Attach the frozen brief once per outbound request. Never mutate saved game turns."""
    if not data.get('tools') or not data.get('stream'):
        return False
    original=data.get('messages',[])
    count=len(original)
    original[:]=collapse_retries(original)
    messages=original
    survey=None
    if read_lots:
        try:
            survey=read_lots()
        except Exception as exc:
            hall.health['surveyError']=type(exc).__name__
    with hall.lock:
        hall.health['collapsedRetries']=count-len(messages)
        note=hall.observe(owner,data.get('messages',[]))
        if baseline:hall.refresh(owner,baseline)
        hall.plan.requests+=1
        try:
            hall.sites.update_lots(hall.counter+1,survey)
            result=hall.sites.lots
            if result is not None:
                hall.health.pop('surveyError',None)
                hall.health['survey']={k:result[k] for k in ('visible','available','occupiedUnzoned','native')}
                hall.health['survey']['candidates']=len(result['lots'])
            else:
                hall.health.pop('survey',None)
        except Exception as exc:
            hall.health.pop('survey',None)
            hall.health['surveyError']=type(exc).__name__
        style=hall.style
        monitor=MONITOR
        if style=='aggressive':
            monitor=monitor.replace('每轮推进前优先并行取得本轮未查的','只在影响施工或复查时按需并行取缺项，复用已有的')
        directive=monitor+hall.inspection(owner)+hall.plan.instruction()+('\n'+DIRECTIVE if note else '')
        if count>len(messages):
            directive+='当前只有一次续玩任务。先调用 search_city_guides 获取最新城市快照，再根据读数作决策，不追补或重放中断的操作。'
        hall.health['lastMayorStyle']=style
    messages=data.get('messages',[])
    if not messages:
        return False
    # Adjust the stock unattended mission on the model-facing copy, never the stored turn.
    for i,msg in enumerate(messages):
        messages[i]=adapt(msg,style)
    if note:
        # Keep model-generated advice inside an existing data result, never a system message.
        for index in range(len(messages)-1,-1,-1):
            msg=messages[index]
            if msg.get('role')!='tool':
                continue
            content=as_dict(msg.get('content'))
            if not content:
                continue
            text=json.dumps(dict(content,councilReferenceOnly=note),ensure_ascii=False,separators=(',',':'))
            messages[index]=dict(msg,content=text)
            break

    if messages[0].get('role')=='system' and isinstance(messages[0].get('content'),str):
        messages[0]=dict(messages[0],content=messages[0]['content']+'\n\n'+directive)
    else:
        messages.insert(0,dict(role='system',content=directive))
    return True
