import re,urllib.request,urllib.error,urllib.parse,time
B="https://www.publicprocurement.be"; out=open("diag.txt","w")
def get(u):
    time.sleep(0.5)
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Aanbestedingsmonitor/1.0 (Adjudica; 1x per dag)"}),timeout=40); return r.status,r.headers.get("content-type"),r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code,"",e.read().decode("utf-8","replace")
    except Exception as e: return 0,"",str(e)
red=lambda t:re.sub(r'(?i)((?:secret|password|token)["\']?\s*[:=]\s*["\'])[^"\']+',r'\1<weg>',t)
def p(*a): print(*a,file=out)
s,c,r=get(B+"/robots.txt"); p("ROBOTS",s,c,r[:1500])
s,c,h=get(B+"/"); p("INDEX",s,red(h)[:4000])

js=[urllib.parse.urljoin(B+"/",x) for x in re.findall(r'(?:src|href)="([^"]+\.js)"',h)]
seen={}; 
for u in list(dict.fromkeys(js)): seen[u]=get(u)[2]
alle=set()
for u,t in list(seen.items()):
    for x in re.findall(r'["\'](?:\./|assets/|/assets/)([\w\-.]+\.js)["\']',t): alle.add(B+"/assets/"+x)
p("chunks",len(alle),sorted(x.split("/")[-1] for x in alle))
K=re.compile(r'(?i)foot|terms|legal|disclaim|condition|policy|privacy|about|help|app-|layout|locale|lang|messages|(?:^|/)(?:nl|en|fr)[-.]')
for u in sorted(x for x in alle if x not in seen and K.search(x.split("/")[-1]))[:40]: seen[u]=get(u)[2]
for u,t in seen.items():
    f=u.split("/")[-1]
    for m in re.finditer(r'(?i)disclaimer|gebruiksvoorwaarden|gebruikersvoorwaarden|conditions (?:générales |d.utilisation)|terms (?:of|and) |termsOf|termsAnd|legalNotice|overbelast|surcharge|automatis(?:ch|é|ed)|https?://[\w.]*bosa[\w./\-]*|[\w.\-/:]+(?:terms|disclaimer|conditions|voorwaarden)[\w.\-/]*\.(?:pdf|html)',t):
        p(f,"..",red(t[max(0,m.start()-120):m.end()+250]).replace("\n"," "))
