"""Generate repository-local cards using GitHub APIs. Python standard library only."""
from pathlib import Path
from html import escape
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json, os, urllib.request, time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets'
USER='yashikasan'
COLORS=['#FF0080','#39FF14','#7FFFD4','#FCEE0A','#B084F5','#F5F5F5']

def request(path, body=None):
    url=path if path.startswith('https://') else 'https://api.github.com/'+path
    headers={'User-Agent':'yashikasan-profile','Accept':'application/vnd.github+json'}
    if os.getenv('GH_TOKEN'):headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    data=json.dumps(body).encode() if body is not None else None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers),timeout=40) as response:
                return json.load(response)
        except Exception:
            if attempt==2:raise
            time.sleep(2**attempt)

def txt(x,y,s,size=16,c='#F5F5F5'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{escape(str(s))}</text>'

def card(title,body,height=190):
    stamp=datetime.now(timezone.utc).strftime('%Y-%m-%d UTC')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}"><style>text{{font-family:Consolas,monospace}}</style><rect x="1" y="1" width="958" height="{height-2}" rx="8" fill="#161B22" stroke="#30404A"/><path d="M20 1H210" stroke="#FF0080" stroke-width="3"/>{txt(24,32,title,15,"#7FFFD4")}{txt(729,32,stamp,12,"#8B949E")}{body}</svg>'

def streaks(days,today):
    longest=run=0
    for day in days:
        run=run+1 if day['contributionCount'] else 0
        longest=max(longest,run)
    eligible=[d for d in days if d['date']<=today.isoformat()]
    if eligible and eligible[-1]['date']==today.isoformat() and not eligible[-1]['contributionCount']:
        eligible.pop()
    current=0
    if eligible and eligible[-1]['date'] in [today.isoformat(),(today-timedelta(days=1)).isoformat()]:
        for d in reversed(eligible):
            if not d['contributionCount']:break
            current+=1
    return current,longest

def main():
    profile=request('users/'+USER)
    repos=[]
    for page in range(1,101):
        batch=request(f'users/{USER}/repos?type=owner&per_page=100&page={page}')
        repos.extend(r for r in batch if not r.get('private'))
        if len(batch)<100:break
    languages=Counter()
    for repo in repos:
        if not repo['fork']:
            languages.update(request(repo['languages_url']))
    query='query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'
    result=request('graphql',{'query':query,'variables':{'login':USER}})
    if result.get('errors'):raise RuntimeError(result['errors'])
    calendar=result['data']['user']['contributionsCollection']['contributionCalendar']
    days=sorted([d for w in calendar['weeks'] for d in w['contributionDays']],key=lambda d:d['date'])
    today=datetime.now(timezone.utc).date()
    days=[d for d in days if d['date']<=today.isoformat()]
    current,longest=streaks(days,today)
    cards={}
    metrics=[('PUBLIC REPOS',len(repos)),('STARS RECEIVED',sum(r['stargazers_count'] for r in repos if not r['fork'])),('FOLLOWERS',profile['followers']),('YEAR CONTRIBUTIONS',calendar['totalContributions'])]
    body=''
    for i,(label,value) in enumerate(metrics):
        x=26+i*234
        body+=txt(x,91,value,34,COLORS[i])+txt(x,125,label,12)
    body+=txt(26,162,'Public repositories / stars on owned non-forks / GitHub contribution calendar',12,'#8B949E')
    cards['stats.svg']=card('GITHUB STATISTICS',body)
    total=sum(languages.values())
    top=languages.most_common(5)
    rest=total-sum(v for _,v in top)
    if rest:top.append(('Other',rest))
    body='';x=26
    for i,(name,value) in enumerate(top):
        width=908*value/max(1,total)
        body+=f'<rect x="{x:.2f}" y="56" width="{width:.2f}" height="15" fill="{COLORS[i]}"/>'
        x+=width
        cx=26+(i%3)*306;cy=106+(i//3)*34
        body+=txt(cx,cy,f'{name}  {value/max(1,total):.1%}',14,COLORS[i])
    body+=txt(26,176,'Language bytes across public non-fork repositories; includes shaders and assets.',12,'#8B949E')
    cards['languages.svg']=card('PROGRAMMING LANGUAGES',body,200)
    body=txt(26,92,str(current)+' DAYS',36,COLORS[0])+txt(26,126,'CURRENT STREAK',12)+txt(350,92,str(longest)+' DAYS',36,COLORS[1])+txt(350,126,'LONGEST IN FETCHED YEAR',12)+txt(26,163,'GitHub dates / today may still be in progress / not an all-time streak record',12,'#8B949E')
    cards['streak.svg']=card('CONTRIBUTION STREAK',body)
    window=days[-90:];maximum=max([d['contributionCount'] for d in window] or [1]) or 1
    body=f'<path d="M26 166H934" stroke="#30404A"/>'
    for i,d in enumerate(window):
        value=d['contributionCount'];h=104*value/maximum;x=26+i*908/max(1,len(window))
        body+=f'<rect x="{x:.2f}" y="{166-h:.2f}" width="6" height="{max(1,h):.2f}" rx="1" fill="{COLORS[0] if value==maximum else COLORS[1]}" opacity="{1 if value else .16}"><title>{d["date"]}: {value} contributions</title></rect>'
    if window:body+=txt(26,194,window[0]['date'],12,'#8B949E')+txt(830,194,window[-1]['date'],12,'#8B949E')
    body+=txt(26,222,f'LAST 90 DAYS / {sum(d["contributionCount"] for d in window)} contributions / daily peak: {maximum}',12,'#7FFFD4')
    cards['activity.svg']=card('CONTRIBUTION ACTIVITY',body,244)
    OUT.mkdir(exist_ok=True)
    # Build all cards before replacing any previous successful snapshot.
    for name,content in cards.items():
        temp=OUT/(name+'.tmp');temp.write_text(content,encoding='utf-8');temp.replace(OUT/name)
    print('Updated four cards from live GitHub data.')

if __name__=='__main__':main()
