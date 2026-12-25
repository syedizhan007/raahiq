from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
import budget_engine as be

from reports import submit

def render(api_key):
    st.caption('RAAHIQ   /   KARACHI     •     PILOT')
    st.title('Kitne paison mein pohanchunga?')
    st.write('Bus miss ho gayi? Abhi ka stop chunein aur jo bus nahi mil rahi usay hata dein.')
    routes=be.load()
    fares=be.prices(routes,be.read('reviewed.csv'),datetime.now(ZoneInfo('Asia/Karachi')).date())
    stops=sorted(be.names(routes))
    a,b=st.columns(2)
    start=a.selectbox('Abhi kahan hain?',stops,index=stops.index('NIPA'))
    end=b.selectbox('Kahan jana hai?',stops,index=stops.index('Johar'))
    a,b,c=st.columns(3)
    total=a.number_input('Shuru ke Rs',0,value=150)
    paid=b.number_input('Kharch huay',0,value=0)
    reserve=c.number_input('Bacha kar rakhein',0,value=0)
    cash=total-paid-reserve
    if cash<0:
        st.error('Kharch aur reserve total se zyada hain.')
        return
    st.metric('Agli rides ke liye',f'Rs {cash}')
    blocked=st.multiselect('Jo service nahi mil rahi',sorted({v[0]['route_id'] for v in routes.values()}))
    rick=st.checkbox('Unverified rickshaw bhi dekhein (chingchi confirm nahi)')
    two=st.checkbox("Do transfers tak dekhein")
    if not st.checkbox("Pink Bus routes shamil karein (sirf eligible riders)"):
        routes={k:v for k,v in routes.items() if v[0]["mode"]!="Pink Bus"}
    walk_limit=st.select_slider("Ek transfer par qareebi stops ka seedha fasla (metres)",[0,200,400,600],value=0)
    options=be.paths(routes,start,end,blocked,rick,two,walk_limit)
    if not options:
        st.info('Dono stops aik hain.' if start==end else 'Is direction mein munasib record nahi mila.')
        return
    st.warning('Sirf listed routes. Boarding side, service aur transfer ka paidal rasta confirm karein.')
    def label(path):
        return '  +  '.join(f"{k} · {routes[k][i-1]['stop_name']} → {routes[k][j-1]['stop_name']} ({i}–{j})" for k,i,j in path)
    def rank(p):
        status,low,high=be.budget(total,paid,reserve,[fares.get(leg) for leg in p])
        return (['fit','risk','unknown','short'].index(status),high or 0,len(p))
    options.sort(key=rank)
    if st.checkbox('Sirf reviewed kiraye wale options jo budget mein hain'):
        options=[p for p in options if rank(p)[0]==0]
        if not options:
            st.info('Is budget mein reviewed kiraye ka match nahi mila. Filter hata kar apna quote daal sakte hain.')
            return
    path=st.selectbox('Route chunein · SMTA official listing, RQ community, RK rickshaw',options,format_func=label)
    quotes=[]
    for n,leg in enumerate(path,1):
        k,i,j=leg
        rows=routes[k][i-1:j]
        with st.container(border=True):
            st.subheader(f"{n}. {rows[0]['route_id']}   ·   {rows[0]['mode']}")
            st.write(' → '.join(r['stop_name'] for r in rows))
            st.caption(f"Source record {k}  ·  {rows[0]['route_status']}")
            st.markdown(f"[Route source]({rows[0]['route_source']})")
            if leg in fares:
                quotes.append(fares[leg])
                st.write('Reviewed range (Rs)',*fares[leg])
            else:
                quote=st.number_input('Apna maloom kiraya (Rs) · 0 agar maloom nahi',0,key=str(leg))
                quotes.append((quote,quote) if quote else None)
    state,lo,hi=be.budget(total,paid,reserve,quotes)
    if state=='unknown':
        st.info('Kiraya confirm nahi. Har ride ka kiraya daalein taake hisaab ho sake.')
    else:
        st.caption('Aapke diye huay ya reviewed kirayon par hisaab')
        st.write(f'Agla kharch Rs {lo}–{hi} · Pehle ka kharch mila kar Rs {paid+lo}–{paid+hi}')
        if state=='fit':
            st.success(f'Reserve ke ilawa kam az kam Rs {cash-hi} bachenge.')
        elif state=='risk':
            st.warning(f'Mehngay kiraye par Rs {hi-cash} kam par sakte hain.')
        else:
            st.error(f'Kam az kam Rs {lo-cash} aur chahiye.')
    with st.expander('Data aur verification'):
        st.write('GPS approximate hain. Har source ka record alag hai. Kiraya sirf is session ke hisaab ke liye hai.')
        st.caption('Route data adapted from M. U. Idrees, RaahIQ (CC BY 4.0), SMTA and Bus Routes Karachi. See Karachi/README.txt.')
        st.dataframe(be.read('fares_reported.csv'))
    with st.expander("Paidal transfer aur boarding"):
        st.caption("Aik naam ke stops mukhtalif sides par ho sakte hain. GPS approximate hai.")
        for a,b in zip(path,path[1:]):
            before=routes[a[0]][a[2]-1]
            after=routes[b[0]][b[1]-1]
            st.write(before['stop_name']+' → '+after['stop_name'])
            if any(not x['latitude'] or x['review_flag'] for x in (before,after)):
                st.info("GPS review pending. Paidal rasta maloom nahi.")
                continue
            xy=[(float(x['longitude']),float(x['latitude'])) for x in (before,after)]
            if xy[0]==xy[1]:
                st.info("Map pin ek hai. Platform aur crossing khud confirm karein.")
                continue
            st.write(f"Seedha fasla taqreeban {be.distance(before,after)} m. Paidal fasla zyada ho sakta hai.")
            if api_key and st.button("Walking route check",key=str((a,b))):
                from bus_finder import get_walking_leg
                try:
                    walk=get_walking_leg(*xy,api_key)
                except Exception:
                    walk=None
                st.write(walk or "Walking route nahi mila.")
        if len(path)==1:
            st.write("Direct ride. Transfer ki zaroorat nahi.")
    with st.expander("Paid fare report karein"):
        import os
        if not os.getenv('FARE_DATABASE_URL'):
            st.caption("Sirf local storage. Cloud restart se reports mit sakti hain.")
        choice=st.selectbox("Kis ride ka kiraya?",path,format_func=lambda x:label((x,)))
        value=st.number_input("Ticket par kitne Rs diye?",1,5000,key='paid_report_'+str(choice))
        if st.button("Review ke liye bhejein",key='report_'+str(choice)):
            try:
                submit(routes,choice,value)
            except Exception:
                st.error("Report save nahi hui. Database check karein.")
            else:
                st.success("Report pending hai. Review se pehle price change nahi hoga.")
