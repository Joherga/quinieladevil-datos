import urllib.request, csv, io, json, datetime
seasons=[]
for y in range(1993,2027):
    seasons.append(f"{y%100:02d}{(y+1)%100:02d}")
matches=[]; seen=set()
for div in ['SP1','SP2']:
 for s in seasons:
  u=f'https://www.football-data.co.uk/mmz4281/{s}/{div}.csv'
  try:
   req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})
   data=urllib.request.urlopen(req,timeout=30).read().decode('utf-8-sig',errors='replace')
   n=0
   for r in csv.DictReader(io.StringIO(data)):
    if not r.get('HomeTeam') or r.get('FTHG') in ('',None): continue
    if r.get('Div','').strip()!=div: continue
    ds=r['Date'].strip()
    d=None
    for fmt in ('%d/%m/%Y','%d/%m/%y'):
        try: d=datetime.datetime.strptime(ds,fmt).date(); break
        except ValueError: pass
    if not d: continue
    key=(d.isoformat(),r['HomeTeam'].strip(),r['AwayTeam'].strip())
    if key in seen: continue
    seen.add(key)
    matches.append([d.isoformat(),1 if div=='SP1' else 2,r['HomeTeam'].strip(),r['AwayTeam'].strip(),int(float(r['FTHG'])),int(float(r['FTAG']))])
    n+=1
   print(div,s,n)
  except Exception as e: print(div,s,'ERROR',e)
matches.sort()
boleto=[('Sevilla','Santander'),('Valencia','Espanol'),('Osasuna','Villarreal'),('Barcelona','Sociedad'),('Vallecano','Malaga'),('Celta','Ath Madrid'),('Alaves','Elche'),('La Coruna','Real Madrid'),('Burgos','Girona'),('Castellon','Granada'),('Ceuta','Eibar'),('Sabadell','Las Palmas'),('Sp Gijon','Leganes'),('Tenerife','Oviedo'),('Ath Bilbao','Betis')]
out={'actualizado':datetime.date.today().isoformat(),'jornada':31,'fecha_boleto':'2026-12-20','boleto':[{'local':a,'visitante':b} for a,b in boleto],'partidos':matches}
json.dump(out,open('/home/hatch/workspace/quiniela-app/datos.json','w'),ensure_ascii=False,separators=(',',':'))
print('TOTAL',len(matches),matches[0][0],matches[-1][0])
