import re
DONE=re.compile(r'^- \d+ \[done\] ')

def compact_todos(text):
    if not isinstance(text,str) or not text.startswith(('### Current todo list\n','### Current todo list\r\n')):return text
    rows=text.splitlines()
    done=[i for i,line in enumerate(rows) if DONE.match(line)]
    if len(done)<=4:return text
    skip=set(done[:-4])
    return '\n'.join([rows[0],f'已省略 {len(skip)} 条历史结项。所有在办项均保留。']+
                     [line if i not in done else line[:125] for i,line in enumerate(rows[1:],1) if i not in skip])

def brief_messages(messages):
    # Only remove an old cycle if it ends before a fresh automatic mission.
    last_job=-1
    copy=[]
    for i,m in enumerate(messages):
        msg={k:v for k,v in m.items() if k not in ('reasoning_content','reasoning')}
        text=msg.get('content')
        if msg.get('role')=='user':
            if isinstance(text,list):
                msg['content']=[dict(t,text=compact_todos(t['text'])) if isinstance(t,dict) and t.get('type')=='text' and 'text' in t else t for t in text]
                text=msg['content'][0].get('text','') if len(text)==1 and isinstance(text[0],dict) else ''
            else:
                msg['content']=text=compact_todos(text)
            if isinstance(text,str) and text.startswith('Continue managing AIRI-Council. Choose the next short stage yourself.') and 'Keep the clock paused for planning.' in text:
                last_job=i
        copy.append(msg)
    if last_job>0:
        # Preserve all player and system messages. Do not split tool-call and reply groups.
        copy=[m for i,m in enumerate(copy) if i>=last_job or m.get('role') not in ('assistant','tool')]
    return copy

def mayor_messages(messages):
    # Recover the ongoing assignment only in a streamed, authenticated game request
    # after the agent has compacted out the user turn. Preserve whole tool groups.
    out=brief_messages(messages)
    def user(m):
        if m.get('role')!='user':return False
        text=m.get('content')
        if isinstance(text,list):
            text=' '.join(t.get('text','') for t in text if isinstance(t,dict) and isinstance(t.get('text'),str))
        return isinstance(text,str) and bool(text.strip()) and not text.strip().startswith('<tool_response>')
    if out and not any(user(m) for m in out):
        first=next((i for i,m in enumerate(out) if m.get('role') not in ('system','developer')),len(out))
        out.insert(first,dict(role='user',content='继续执行 AIRI-Council 已授权的当前阶段。依据最近的真实工具回执继续，勿重放已完成的操作；按发展路线图核验目标。'))
    return out

def bureau(role):
    if role=='audit':return 'xhigh',640
    if role in ('finance','planning'):return 'xhigh',384
    return 'medium',192
