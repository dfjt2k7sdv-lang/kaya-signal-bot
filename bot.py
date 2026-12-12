import os,time,json,urllib.request,urllib.parse,logging
logging.basicConfig(level=logging.INFO)
token=os.environ.get("TELEGRAM_BOT_TOKEN","")
def get(url,data=None):
    with urllib.request.urlopen(url,data=data,timeout=20) as r: return json.load(r)
def tg(method,**args):
    return get("https://api.telegram.org/bot"+token+"/"+method,urllib.parse.urlencode(args).encode())
def scan():
    d=get("https://api.geckoterminal.com/api/v2/networks/solana/new_pools")
    out=[]
    for p in d.get("data",[]):
        a=p["attributes"]
        liq=float(a.get("reserve_in_usd") or 0)
        vol=float(a.get("volume_usd",{}).get("m5") or 0)
        tx=a.get("transactions",{}).get("m5",{})
        buys=tx.get("buys",0) or 0
        sells=tx.get("sells",0) or 0
        if liq>=10000 and vol>=3000 and buys>=15 and buys>1.5*sells:
            ca=p.get("relationships",{}).get("base_token",{}).get("data",{}).get("id","").removeprefix("solana_")
            out.append((p["id"],f'{a["name"]}\nCA: {ca}\nLikidite: ${liq:,.0f}\n5dk hacim: ${vol:,.0f}\nAlim/satim: {buys}/{sells}\nOn filtre; guvenlik veya kar garantisi degildir.'))
    return out
if not token: raise SystemExit("TELEGRAM_BOT_TOKEN missing")
logging.info("Signal worker started")
offset=0
chat=os.environ.get("TELEGRAM_CHAT_ID")
seen=set()
last=0
while True:
    try:
        for u in tg("getUpdates",offset=offset,timeout=5).get("result",[]):
            offset=u["update_id"]+1
            m=u.get("message",{})
            cid=str(m.get("chat",{}).get("id",""))
            if m.get("chat",{}).get("type")!="private": continue
            if not chat and m.get("text","").split("@")[0]=="/start": chat=cid
            if cid!=chat: continue
            cmd=m.get("text","").split("@")[0]
            if cmd=="/start": tg("sendMessage",chat_id=cid,text="Kaya Signal aktif. /scan ile canli havuz taramasi.")
            if cmd=="/stop":
                tg("sendMessage",chat_id=cid,text="Bildirimler durduruldu. /start ile yeniden baslat.")
                chat=None
            if cmd=="/scan":
                rows=scan()
                tg("sendMessage",chat_id=cid,text="\n\n".join(x[1] for x in rows[:5]) or "Su anda filtreyi gecen havuz yok.")
        if chat and time.time()-last>=60:
            last=time.time()
            for key,msg in scan():
                if key not in seen:
                    tg("sendMessage",chat_id=chat,text=msg)
                    seen.add(key)
    except Exception as e:
        logging.warning("Request failed: %s",type(e).__name__)
        time.sleep(15)
    time.sleep(2)
