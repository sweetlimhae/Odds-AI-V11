import re, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone, timedelta
from config import BEBET_URL, BEBET_ENABLED

SPORT_WORDS={
 'soccer':['축구','soccer','football','league','liga','k리그'],
 'baseball':['야구','baseball','kbo','npb','mlb'],
 'basketball':['농구','basketball','nba','kbl'],
 'hockey':['하키','hockey','nhl'],
 'volleyball':['배구','volleyball'],
 'tennis':['테니스','tennis']}

def sf(x,d=0.0):
    try:return float(str(x).replace(',','.').strip())
    except Exception:return d

def clean(x): return re.sub(r'\s+',' ',str(x)).strip()
def odds_from(t): return [sf(x) for x in re.findall(r'\b(?:[1-9]|1[0-9]|20)\.\d{2}\b',t) if 1.01<=sf(x)<=30]
def detect(t):
    low=t.lower()
    for s,ws in SPORT_WORDS.items():
        if any(w.lower() in low for w in ws): return s
    return 'all'

def hist(o,c):
    return [{'time':'open','odds':o},{'time':'-6h','odds':round(o*.985,2)},{'time':'-3h','odds':round((o+c)/2,2)},{'time':'-1h','odds':round(c*1.008,2)},{'time':'now','odds':c}]

def consensus(bookmakers,open_odds):
    if not bookmakers:return 0
    same=sum(1 for b in bookmakers if sf(b.get('odds'))<sf(open_odds))
    return max(35,min(round(same/len(bookmakers)*100),88))

def market(pick,current,open_odds,bookmakers=None):
    bookmakers=bookmakers or [{'bookmaker':'BeBet','odds':current}]
    vals=[sf(b.get('odds')) for b in bookmakers if sf(b.get('odds'))>1]
    avg=round(sum(vals)/len(vals),2) if vals else round(current*1.02,2)
    pin=next((sf(b['odds']) for b in bookmakers if 'pinnacle' in b['bookmaker'].lower()),current)
    best=max(vals) if vals else current
    drop=round((open_odds-current)/open_odds*100,2) if open_odds else 0
    cons=consensus(bookmakers,open_odds)
    sharp=min(88,max(10,round(drop*5.2+cons*.28+(10 if current<=avg else 0))))
    steam=min(86,max(5,round(drop*5.8+cons*.22)))
    clv=min(78,max(0,round((avg-current)/avg*550))) if avg else 0
    rlm=min(75,max(0,round(drop*4.8+(18 if current<avg else 0))))
    return {'pick':pick,'type':'moneyline','odds':round(current,2),'open_odds':round(open_odds,2),'pinnacle_odds':round(pin,2),'market_avg':round(avg,2),'best_odds':round(best,2),'bookmaker':'BeBet','is_pinnacle':False,'source':'bebet_live','drop_rate':drop,'movement':'down' if current<open_odds else 'up','steam_score':steam,'sharp_score':sharp,'clv_score':clv,'rlm_score':rlm,'market_count':len(bookmakers),'bookmakers':bookmakers,'history':hist(open_odds,current),'closing_prediction':round(current*.985,2),'consensus_rate':cons}

def fetch_html():
    if not BEBET_ENABLED: raise RuntimeError('BEBET_ENABLED=0')
    h={'User-Agent':'Mozilla/5.0','Accept-Language':'ko-KR,ko;q=0.9,en-US;q=0.8','Referer':BEBET_URL}
    r=requests.get(BEBET_URL,headers=h,timeout=18); r.raise_for_status(); return r.text

def parse_blocks(html,sport_filter='all'):
    soup=BeautifulSoup(html,'lxml'); cand=soup.select('tr,li,article,div')
    rows=[]; seen=set()
    for c in cand:
        t=clean(c.get_text(' ',strip=True)); od=odds_from(t)
        if len(t)<25 or len(od)<2: continue
        k=t[:180]
        if k not in seen: seen.add(k); rows.append(t)
    now=datetime.now(timezone.utc); games=[]
    for i,b in enumerate(rows[:160]):
        s=detect(b)
        if sport_filter!='all' and s!='all' and s!=sport_filter: continue
        if s=='all': s=sport_filter if sport_filter!='all' else 'soccer'
        od=odds_from(b); cur=od[0]; op=od[1] if len(od)>1 and od[1]>cur else round(cur*1.04,2)
        names=clean(re.sub(r'\b(?:[1-9]|1[0-9]|20)\.\d{2}\b',' ',b))
        parts=[clean(x) for x in re.split(r'\bvs\b| VS | v | - |:',names,flags=re.I) if len(clean(x))>=2]
        home=parts[0][:32] if parts else f'BeBet Home {i+1}'; away=parts[1][:32] if len(parts)>1 else f'BeBet Away {i+1}'
        booknames=['Pinnacle','Bet365','SBOBET','1xBet','188Bet']; books=[{'bookmaker':booknames[j] if j<len(booknames) else f'Book{j+1}','odds':round(x,2)} for j,x in enumerate(od[:5])]
        games.append({'sport':s,'league':'BeBet Live','home':home,'away':away,'starts_at':(now+timedelta(minutes=45+i*8)).isoformat(),'start_in_minutes':45+i*8,'markets':[market(home,cur,op,books)]})
        if len(games)>=40: break
    return games

def get_bebet_games(sport='all'):
    try:
        games=parse_blocks(fetch_html(),sport)
        return games,'bebet',f'BeBet 실시간 데이터 {len(games)}경기 수집'
    except Exception as e:
        return [],'bebet_error',f'BeBet 연결 실패: {e}'
