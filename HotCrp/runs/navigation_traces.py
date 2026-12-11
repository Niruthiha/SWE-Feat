import json,sys,os,glob
src,out=sys.argv[1],sys.argv[2]
for d in ['default','modular_plain','parnas_plain','modular_reuse_plain']:
    for step in sorted(glob.glob(f'{src}/{d}/1[01]?-*')):
        tp=step+'/transcript.jsonl'
        if not os.path.exists(tp): continue
        lines=[]; n=0; res={}
        for l in open(tp,encoding='utf8'):
            e=json.loads(l)
            if e.get('type')=='system' and e.get('subtype')=='compact_boundary': lines.append('=== COMPACTION ===')
            if e.get('type')=='user':
                c=e['message'].get('content')
                if isinstance(c,list):
                    for b in c:
                        if b.get('type')=='tool_result':
                            t=b.get('content'); t=t if isinstance(t,str) else ' '.join(x.get('text','') for x in t if isinstance(x,dict))
                            t=t.strip().replace('\n',' | ')
                            lines.append('   -> '+t[:220])
                elif isinstance(c,str) and n==0: pass
            if e.get('type')!='assistant': continue
            for b in e['message']['content']:
                if b['type']=='text' and b['text'].strip(): lines.append('SAY: '+b['text'].strip().replace('\n',' ')[:600])
                elif b['type']=='tool_use':
                    n+=1; i=b['input']
                    if b['name']=='Bash': s=i.get('command','')
                    elif b['name'] in('Read',): s=f"{i.get('file_path')} off={i.get('offset')} lim={i.get('limit')}"
                    elif b['name'] in('Edit','Write'): s=f"{i.get('file_path')} ({len(i.get('new_string',i.get('content','')))} chars)"
                    else: s=json.dumps(i)[:300]
                    lines.append(f"[{n}] {b['name']}: "+s.replace('\n',' \\n ')[:400])
        name=f"{d}__{os.path.basename(step)}.txt"
        open(f'{out}/{name}','w',encoding='utf8').write('\n'.join(lines))
        print(name,n,len('\n'.join(lines)))
