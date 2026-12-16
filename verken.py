import monitor as m,json,datetime as dt,collections,traceback
out={}
orig=m.http_json; tok={}; tel=[0]
def spy(u,b=None,h=None,**k):
    if h and "Authorization" in h: tok.update(h)
    tel[0]+=1; return orig(u,b,h,**k)
m.http_json=spy
try:
    T=dt.date.today(); R=m.haal_eproc({},T-dt.timedelta(2),T)
    out["n"]=len(R); out["aanvragen"]=tel[0]; out["soort"]=dict(collections.Counter(r["soort"] for r in R)); out["dat"]=[min(r["gepubliceerd"] for r in R),max(r["gepubliceerd"] for r in R)]
    out["vb"]=R[:2]
    for terms in (["Fluvius"],["postdiensten"],["postophaling"]):
        m.time.sleep(1.5)
        try:
            j=spy(m.EPROC+"/api/sea/search/publications",{"includeOrganisationChildren":True,"page":1,"pageSize":100,"terms":terms},tok)
            out[terms[0]]=[j.get("totalCount")]+[dict(m.eproc_naar_record(p),ted=p.get("tedPublished"),st=p.get("noticeSubType")) for p in j["publications"]]
        except Exception as e: out[terms[0]]=str(e)[:500]
except Exception: out["fout"]=traceback.format_exc()[-1500:]
json.dump(out,open("diag.txt","w"),ensure_ascii=False)
