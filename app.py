import math
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
import budget_engine as be
import live_bus
import karachi_tracker as tracker

@st.cache_data(ttl=20,show_spinner=False)
def public_feed(params):
    return tracker.query(params)

@st.cache_data(ttl=15, show_spinner=False)
def feed():
    return live_bus.fetch()

@st.fragment(run_every=20)
def status(k,i,stops):
    try:
        data=feed()
    except Exception:
        data=[]
    now=int(time.time())
    bus=live_bus.arrival(data,k,i,now)
    if bus:
        minutes=math.ceil((bus['arrival']-now)/60)
        clock=datetime.fromtimestamp(bus['arrival'],ZoneInfo('Asia/Karachi')).strftime('%I:%M %p')
        st.success(f"Operator GPS · {minutes} min · {clock}")
        st.write(f"Aakhri stop **{stops[bus['last_seq']-1]}** · {now-bus['timestamp']} sec pehle")
        st.link_button("Bus ki location dekhein",f"https://maps.google.com/?q={bus['lat']},{bus['lon']}")
    else:
        params=tracker.match(k,stops[i-1])
        try:
            update=public_feed(params) if params else None
            if update and abs(time.time()-update['checked']/1000)>90:
                update=None
        except Exception:
            update=None
        nearby=next((x for x in update['buses'] if x['position']<=0),None) if update else None
        if nearby:
            st.success(f"GPS report · {nearby['near']} ke qareeb")
            if nearby['eta'] is not None:
                st.write(f"GPS aur timetable ka andaza · {nearby['eta']} min")
            st.link_button("Location dekhein",f"https://maps.google.com/?q={nearby['lat']},{nearby['lon']}")
        else:
            st.caption('Bus kab aayegi? Abhi live time maloom nahi.')
            if update and update.get('scheduled'):
                st.caption(f"Timetable · {update['scheduled']} PKT (live ETA nahi)")
        if params:
            st.caption('Source · Bus Kahan Hai')
    try:
        seen=live_bus.sightings(k,i)
        if seen:
            seq,ts=seen
            st.info(f"Musafir ki report · {stops[seq-1]} par {max(0,now-ts)//60} min pehle bus dekhi gayi. GPS se tasdeeq nahi hui.")
    except Exception:
        st.caption('Musafiron ki updates abhi nahi mil rahin.')

def simple():
    st.markdown('''<style>
    .stMainBlockContainer {max-width:640px;padding-top:3.8rem}
    .stButton button {min-height:3rem;border-radius:14px}
    .stApp {background:#f5faf8}
    h1,h2,h3 {color:#123934;letter-spacing:-.035em}
    [data-testid="stVerticalBlockBorderWrapper"] {background:white;border-radius:18px}
    </style>''',unsafe_allow_html=True)
    st.markdown("**RaahiQ**　 /　 Karachi")
    st.title('Kahan jana hai?')
    routes={k:v for k,v in be.load().items() if not k.startswith('RK_') and v[0]['mode']!='Pink Bus'}
    names=sorted(be.names(routes),key=str.casefold)
    def clear():
        st.session_state.pop('trip',None)
    with st.container(border=True):
        a=st.selectbox('Kahan se?',names,index=None,placeholder='Apna stop likhein',on_change=clear)
        b=st.selectbox('Kahan tak?',names,index=None,placeholder='Manzil likhein',on_change=clear)
        if st.button('Bus dhoondo',type='primary',width='stretch'):
            if not a or not b or a==b:
                st.warning('Do alag stops chunein.')
            else:
                st.session_state.trip=(a,b)
    if st.session_state.get('trip')==(a,b):
        choices=be.paths(routes,a,b)
        choices.sort(key=lambda path:(len(path),sum(not k.startswith('SMTA_') for k,i,j in path)))
        if not choices:
            st.info('Is taraf ka route nahi mila. Qareebi stop ya mazeed options try karein.')
        else:
            def label(path):
                return ' → '.join(routes[k][0]['route_id'] for k,i,j in path)
            unique={}
            for path in choices:
                unique.setdefault(tuple((routes[k][0]['route_id'],routes[k][j-1]['stop_name']) for k,i,j in path),path)
            paths=list(unique.values())
            path=paths[0]
            if len(paths)>1:
                path=st.selectbox('Bus ka option',paths,format_func=lambda p:label(p)+(' · '+routes[p[0][0]][p[0][2]-1]['stop_name'] if len(p)>1 else ''),key=str((a,b)))
            for n,(k,i,j) in enumerate(path):
                rows=routes[k]
                stops=[x['stop_name'] for x in rows]
                with st.container(border=True):
                    st.caption('Seedhi bus' if len(path)==1 else f'Bus {n+1} / 2')
                    st.subheader(f"{rows[0]['route_id']} · {rows[0]['destination']} ki taraf")
                    st.write(f"**{stops[i-1]}** se charhein  →  **{stops[j-1]}** par utrein")
                    if not k.startswith('SMTA_'):
                        st.caption('Community route · conductor se confirm karein.')
                    status(k,i,stops)
                    with st.expander('Rastay ke stops aur bus ki report'):
                        st.write(' → '.join(stops[i-1:j]))
                        st.caption('Sirf tab report karein jab isi taraf ki bus abhi apne stop par dekhi ho.')
                        if st.button(f'{stops[i-1]} par bus dekhi',key=f'seen-{k}-{i}-{n}'):
                            try:
                                live_bus.sightings(k,i,True)
                                st.success('Report mil gayi. Update 20 seconds mein nazar aayegi.')
                            except Exception:
                                st.error('Report save nahi hui.')
            st.caption('Charhne se pehle kiraya aur road ki side confirm karein.')
    st.link_button('Bus number se GPS check karein',tracker.BASE,width='stretch')
    if st.button('Mazeed options · Budget, maps aur traffic',type='tertiary'):
        st.session_state.advanced=True
        st.rerun()

if st.session_state.get('advanced'):
    import runpy
    runpy.run_path('advanced.py')
else:
    st.set_page_config(page_title='RaahiQ · Karachi',page_icon='🚌',layout='centered')
    simple()
