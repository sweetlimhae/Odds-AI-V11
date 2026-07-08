from datetime import datetime, timezone, timedelta
from collector_bebet import get_bebet_games
from collector_liveman import get_liveman_soccer_games

def avg(nums):
    nums=[n for n in nums if n and n>1]
    return round(sum(nums)/len(nums),2) if nums else 0

def pct_drop(open_odds,current_odds):
    if not open_odds or not current_odds:return 0
    return round((open_odds-current_odds)/open_odds*100,2)

def hist(o,c):
    return [{'time':'open','odds':o},{'time':'-6h','odds':round(o*.97,2)},{'time':'-3h','odds':round((o+c)/2,2)},{'time':'-1h','odds':round(c*1.01,2)},{'time':'now','odds':c}]

def consensus(bookmakers,open_odds):
    if not bookmakers or not open_odds:return 0
    same=sum(1 for b in bookmakers if b.get('odds',0)<open_odds)
    return max(35,min(round(same/len(bookmakers)*100),88))

def make_market(pick,open_odds,bookmakers):
    pin=next((b['odds'] for b in bookmakers if b['bookmaker'].lower()=='pinnacle'),None)
    vals=[b['odds'] for b in bookmakers]; mavg=avg(vals); best=max(vals); cur=pin or mavg
    d=pct_drop(open_odds,cur); cons=consensus(bookmakers,open_odds)
    sharp=min(88,max(10,round(d*5.2+cons*.28+(10 if cur<=mavg else 0))))
    steam=min(86,max(5,round(d*5.8+cons*.22)))
    clv=min(78,max(0,round((mavg-cur)/mavg*550))) if mavg else 0
    rlm=min(75,max(0,round(d*4.8+(18 if cur<mavg else 0))))
    return {'pick':pick,'type':'moneyline','odds':cur,'open_odds':open_odds,'pinnacle_odds':pin,'market_avg':mavg,'best_odds':best,'bookmaker':'Pinnacle' if pin else 'Market Avg','is_pinnacle':bool(pin),'source':'fallback_primary_model','drop_rate':d,'movement':'down' if cur<open_odds else 'up','steam_score':steam,'sharp_score':sharp,'clv_score':clv,'rlm_score':rlm,'market_count':len(bookmakers),'bookmakers':bookmakers,'history':hist(open_odds,cur),'closing_prediction':round(cur*.985,2),'consensus_rate':cons}

def fallback_games(sport='all',minutes=1440):
    now=datetime.now(timezone.utc)
    games=[
      {'sport':'baseball','league':'KBO','home':'LG Twins','away':'KIA Tigers','starts_at':(now+timedelta(minutes=120)).isoformat(),'start_in_minutes':120,'markets':[make_market('KIA Tigers',2.24,[{'bookmaker':'Pinnacle','odds':1.98},{'bookmaker':'Bet365','odds':2.05},{'bookmaker':'SBOBET','odds':2.02},{'bookmaker':'1xBet','odds':2.08},{'bookmaker':'188Bet','odds':2.04}])]},
      {'sport':'baseball','league':'NPB','home':'Yomiuri Giants','away':'Hanshin Tigers','starts_at':(now+timedelta(minutes=150)).isoformat(),'start_in_minutes':150,'markets':[make_market('Hanshin Tigers',2.01,[{'bookmaker':'Pinnacle','odds':1.83},{'bookmaker':'Bet365','odds':1.87},{'bookmaker':'SBOBET','odds':1.86},{'bookmaker':'1xBet','odds':1.90},{'bookmaker':'188Bet','odds':1.88}])]},
      {'sport':'soccer','league':'EPL Fallback','home':'Arsenal','away':'Chelsea','starts_at':(now+timedelta(minutes=180)).isoformat(),'start_in_minutes':180,'markets':[make_market('Arsenal',1.91,[{'bookmaker':'Pinnacle','odds':1.78},{'bookmaker':'Bet365','odds':1.82},{'bookmaker':'SBOBET','odds':1.80},{'bookmaker':'1xBet','odds':1.84},{'bookmaker':'188Bet','odds':1.81}])]},
      {'sport':'basketball','league':'NBA','home':'Lakers','away':'Warriors','starts_at':(now+timedelta(minutes=210)).isoformat(),'start_in_minutes':210,'markets':[make_market('Warriors',2.10,[{'bookmaker':'Pinnacle','odds':1.92},{'bookmaker':'Bet365','odds':1.96},{'bookmaker':'SBOBET','odds':1.95},{'bookmaker':'1xBet','odds':1.98},{'bookmaker':'188Bet','odds':1.94}])]},
      {'sport':'hockey','league':'NHL','home':'Rangers','away':'Bruins','starts_at':(now+timedelta(minutes=240)).isoformat(),'start_in_minutes':240,'markets':[make_market('Bruins',2.08,[{'bookmaker':'Pinnacle','odds':1.91},{'bookmaker':'Bet365','odds':1.95},{'bookmaker':'SBOBET','odds':1.94},{'bookmaker':'1xBet','odds':1.97},{'bookmaker':'188Bet','odds':1.96}])]},
    ]
    if sport!='all': games=[g for g in games if g['sport']==sport]
    return [g for g in games if 0<=g['start_in_minutes']<=int(minutes)]

def get_games(sport='all',minutes=1440):
    games=[]; notices=[]
    bebet,mode,notice=get_bebet_games(sport)
    if bebet:
        games.extend(bebet); notices.append(notice)
    else:
        notices.append(notice)
        if sport in ['all','soccer']:
            soccer,smode,snotice=get_liveman_soccer_games()
            if soccer: games.extend(soccer)
            notices.append('축구 보조소스: '+snotice)
        fb=fallback_games(sport,minutes)
        games.extend(fb); notices.append(f'백업 모델 {len(fb)}경기 로드')
    games=[g for g in games if 0<=g.get('start_in_minutes',0)<=int(minutes)]
    return games,'bebet_live_final',' / '.join(notices)
