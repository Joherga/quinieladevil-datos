import urllib.request, csv, io, json, datetime, re, html, os, unicodedata

BASE=os.path.dirname(os.path.abspath(__file__))
RUTA_DATOS=os.path.join(BASE,'datos.json')

# --- Boleto automático desde La Rana de Tres Patas (página pública) ---
MAPA={
 'SEVILLA':'Sevilla','RACING SANTANDER':'Santander','RACING':'Santander','VALENCIA':'Valencia',
 'ESPANYOL':'Espanol','OSASUNA':'Osasuna','VILLARREAL':'Villarreal','BARCELONA':'Barcelona',
 'REAL SOCIEDAD':'Sociedad','RAYO VALLECANO':'Vallecano','MALAGA':'Malaga','CELTA':'Celta',
 'AT. MADRID':'Ath Madrid','ATLETICO':'Ath Madrid','ATLETICO MADRID':'Ath Madrid','ALAVES':'Alaves',
 'ELCHE':'Elche','DEPORTIVO':'La Coruna','REAL MADRID':'Real Madrid','BURGOS':'Burgos',
 'GIRONA':'Girona','CASTELLON':'Castellon','GRANADA':'Granada','CEUTA':'Ceuta','EIBAR':'Eibar',
 'SABADELL':'Sabadell','LAS PALMAS':'Las Palmas','SPORTING':'Sp Gijon','SPORTING GIJON':'Sp Gijon',
 'LEGANES':'Leganes','TENERIFE':'Tenerife','R. OVIEDO':'Oviedo','OVIEDO':'Oviedo',
 'ATHLETIC CLUB':'Ath Bilbao','ATHLETIC':'Ath Bilbao','BETIS':'Betis','GETAFE':'Getafe',
 'LEVANTE':'Levante','MALLORCA':'Mallorca','REAL ZARAGOZA':'Zaragoza','ZARAGOZA':'Zaragoza',
 'ALMERIA':'Almeria','CADIZ':'Cadiz','VALLADOLID':'Valladolid','CORDOBA':'Cordoba',
 'ALBACETE':'Albacete','HUESCA':'Huesca','MIRANDES':'Mirandes','ANDORRA':'Andorra',
 'ELDENSE':'Eldense','CULTURAL LEONESA':'Cultural Leonesa','LEONESA':'Cultural Leonesa',
 'REAL BETIS':'Betis','R. BETIS':'Betis','CELTA VIGO':'Celta','R. CELTA':'Celta',
 'REAL OVIEDO':'Oviedo','R. SOCIEDAD':'Sociedad','RAYO':'Vallecano',
 'DEPORTIVO CORUNA':'La Coruna','DEPORTIVO LA CORUNA':'La Coruna','REAL VALLADOLID':'Valladolid',
 'REAL SPORTING':'Sp Gijon','REAL RACING':'Santander','RACING DE SANTANDER':'Santander',
}
MESES={'enero':1,'febrero':2,'marzo':3,'abril':4,'mayo':5,'junio':6,'julio':7,'agosto':8,
 'septiembre':9,'octubre':10,'noviembre':11,'diciembre':12}

def normaliza(nombre):
    n=html.unescape(nombre).strip()
    n=re.sub(r'\s*\([Mm]\)\s*$','',n).strip()
    clave=''.join(c for c in unicodedata.normalize('NFD',n.upper()) if unicodedata.category(c)!='Mn')
    clave=re.sub(r'\s+',' ',clave).strip()
    return MAPA.get(clave,n)

def boleto_automatico():
    """Devuelve (jornada, fecha_iso, boleto) o None si algo falla."""
    req=urllib.request.Request('https://www.laranadetrespatas.com/la-quiniela',
        headers={'User-Agent':'Mozilla/5.0'})
    pagina=urllib.request.urlopen(req,timeout=30).read().decode('utf-8',errors='replace')
    m=re.search(r'jornada\s+(\d+)\s+de La Quiniela\s*\((\d+)\s+de\s+(\w+)',pagina,re.I)
    if not m: return None
    jornada=int(m.group(1)); dia=int(m.group(2)); mes=MESES.get(m.group(3).lower())
    if not mes: return None
    hoy=datetime.date.today()
    fecha=datetime.date(hoy.year,mes,dia)
    if (fecha-hoy).days<-60: fecha=datetime.date(hoy.year+1,mes,dia)
    # Celdas de la tabla del boleto: "Local (M) - Visitante (M)" x14 y pleno en celdas sueltas
    tds=re.findall(r'<td[^>]*>(.*?)</td>',pagina,re.S)
    celdas=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t))).strip() for t in tds]
    partidos=[]
    for c in celdas:
        mm=re.match(r'^(.+?)\s*\(M\)\s*-\s*(.+?)\s*\(M\)$',c)
        if mm: partidos.append((normaliza(mm.group(1)),normaliza(mm.group(2))))
        if len(partidos)==14: break
    if len(partidos)!=14: return None
    # Pleno: dos celdas "Equipo (M)" sueltas tras el partido 14
    resto=celdas[celdas.index([c for c in celdas if re.match(r'^.+?\(M\)\s*-',c)][13])+1:]
    sueltos=[re.sub(r'\s*\(M\)\s*$','',c).strip() for c in resto if re.match(r'^.+?\(M\)$',c)]
    if len(sueltos)<2: return None
    partidos.append((normaliza(sueltos[0]),normaliza(sueltos[1])))
    if len(partidos)!=15: return None
    return jornada,fecha.isoformat(),partidos

def boleto_anterior():
    try:
        d=json.load(open(RUTA_DATOS))
        return d['jornada'],d['fecha_boleto'],[(b['local'],b['visitante']) for b in d['boleto']]
    except Exception:
        return 31,'2026-12-20',[('Sevilla','Santander'),('Valencia','Espanol'),('Osasuna','Villarreal'),('Barcelona','Sociedad'),('Vallecano','Malaga'),('Celta','Ath Madrid'),('Alaves','Elche'),('La Coruna','Real Madrid'),('Burgos','Girona'),('Castellon','Granada'),('Ceuta','Eibar'),('Sabadell','Las Palmas'),('Sp Gijon','Leganes'),('Tenerife','Oviedo'),('Ath Bilbao','Betis')]

# --- Histórico de resultados (football-data.co.uk) ---
_hoy=datetime.date.today()
_ultima_temporada=_hoy.year if _hoy.month>=7 else _hoy.year-1
seasons=[f"{y%100:02d}{(y+1)%100:02d}" for y in range(1993,_ultima_temporada+1)]
ALIAS_DATOS={'Leonesa':'Cultural Leonesa','Villareal':'Villarreal','U.Las Palmas':'Las Palmas'}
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
    ds=r['Date'].strip(); d=None
    for fmt in ('%d/%m/%Y','%d/%m/%y'):
        try: d=datetime.datetime.strptime(ds,fmt).date(); break
        except ValueError: pass
    if not d: continue
    key=(d.isoformat(),r['HomeTeam'].strip(),r['AwayTeam'].strip())
    if key in seen: continue
    seen.add(key)
    matches.append([d.isoformat(),1 if div=='SP1' else 2,ALIAS_DATOS.get(r['HomeTeam'].strip(),r['HomeTeam'].strip()),ALIAS_DATOS.get(r['AwayTeam'].strip(),r['AwayTeam'].strip()),int(float(r['FTHG'])),int(float(r['FTAG']))])
    n+=1
   print(div,s,n)
  except Exception as e: print(div,s,'ERROR',e)
matches.sort()

try:
    auto=boleto_automatico()
except Exception as e:
    print('Boleto automatico ERROR',e); auto=None
# No retroceder de jornada si la pagina devuelve un boleto antiguo, ni aceptar duplicados
_previo=boleto_anterior()
if auto and (auto[0]<_previo[0] or len({t for par in auto[2] for t in par})<28):
    print('Boleto automatico descartado (jornada anterior o equipos duplicados):',auto[0])
    auto=None
if auto:
    jornada,fecha_boleto,boleto=auto
    print('Boleto automatico: jornada',jornada,fecha_boleto,boleto)
else:
    jornada,fecha_boleto,boleto=boleto_anterior()
    print('Boleto automatico no disponible; conservo el anterior: jornada',jornada,fecha_boleto)

# Cierre de venta estimado: dia anterior a la fecha del boleto a las 14:00 (orientativo)
cierre=(datetime.date.fromisoformat(fecha_boleto)-datetime.timedelta(days=1)).isoformat()+'T14:00:00'
out={'actualizado':datetime.date.today().isoformat(),'jornada':jornada,'fecha_boleto':fecha_boleto,
 'cierre_venta':cierre,'cierre_orientativo':True,
 'boleto':[{'local':a,'visitante':b} for a,b in boleto],'partidos':matches}
# Guardia: si la fuente falla a medias, no machacar el historico bueno con uno truncado
try:
    _previos=len(json.load(open(RUTA_DATOS)).get('partidos',[]))
except Exception:
    _previos=0
if len(matches)<20000 or (_previos and len(matches)<_previos*0.9):
    raise SystemExit(f'ERROR: solo {len(matches)} partidos (antes {_previos}); no sobrescribo datos.json')
json.dump(out,open(RUTA_DATOS,'w'),ensure_ascii=False,separators=(',',':'))
print('TOTAL',len(matches),matches[0][0],matches[-1][0])
